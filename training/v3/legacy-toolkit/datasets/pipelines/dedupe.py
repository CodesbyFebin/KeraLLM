"""Near-duplicate removal with MinHash + LSH banding.

Web corpora are 30-60% near-duplicates (syndicated news, mirrors, boilerplate
pages with one changed line). Exact hashing misses all of it, so this uses
5-word shingles, a 128-slot MinHash signature and 16x8 banding, then keeps one
representative per cluster.

The signature uses a multiply-shift family over 64-bit hashes rather than 128
independent hash functions: it is the standard cheap construction, and for
dedupe the only thing that matters is that similar documents collide more often
than dissimilar ones.

Usage:
    python dedupe.py --in filtered.jsonl --out deduped.jsonl --threshold 0.8
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from dataclasses import dataclass

import numpy as np

MASK64 = (1 << 64) - 1


@dataclass
class DedupeConfig:
    shingle_size: int = 5
    num_perm: int = 128
    bands: int = 16  # num_perm / bands == rows per band
    threshold: float = 0.8
    min_tokens: int = 5  # documents shorter than this are never clustered
    seed: int = 17

    def rows(self) -> int:
        return self.num_perm // self.bands

    def fingerprint(self) -> str:
        import hashlib as h

        return h.sha256(json.dumps(self.__dict__, sort_keys=True).encode()).hexdigest()[:12]


def _permutations(num_perm: int, seed: int) -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    a = rng.integers(1, 2**32, size=num_perm, dtype=np.uint64) | np.uint64(1)
    b = rng.integers(0, 2**32, size=num_perm, dtype=np.uint64)
    return a, b


def _shingle_hashes(tokens: list[str], k: int) -> np.ndarray:
    if len(tokens) < k:
        k = max(1, len(tokens))
    hashes = [
        int.from_bytes(
            hashlib.blake2b(" ".join(tokens[i : i + k]).encode("utf-8"), digest_size=8).digest(),
            "little",
        )
        for i in range(len(tokens) - k + 1)
    ]
    return np.array(hashes or [0], dtype=np.uint64)


MAX_SHINGLES = 4096  # cap per document so a 200 KB page cannot blow up memory


def minhash(tokens: list[str], cfg: DedupeConfig, perms) -> np.ndarray | None:
    if len(tokens) < cfg.min_tokens:
        return None
    a, b = perms
    sh = _shingle_hashes(tokens, cfg.shingle_size)
    if sh.size > MAX_SHINGLES:  # deterministic subsample
        step = sh.size // MAX_SHINGLES + 1
        sh = sh[::step][:MAX_SHINGLES]
    # uint64 arithmetic wraps modulo 2**64 in numpy, which is exactly the
    # multiply-shift family we want: no big-int work, no per-perm Python loop.
    with np.errstate(over="ignore"):
        sig = (a[:, None] * sh[None, :] + b[:, None]).min(axis=1)
    return sig.astype(np.uint64)


def band_keys(sig: np.ndarray, cfg: DedupeConfig) -> list[tuple[int, tuple]]:
    rows = cfg.rows()
    keys = []
    for band in range(cfg.bands):
        chunk = sig[band * rows : (band + 1) * rows]
        keys.append((band, tuple(int(v) for v in chunk)))
    return keys


def dedupe(records, cfg: DedupeConfig | None = None, field: str = "text"):
    """Yield (record, duplicate_of_index_or_None)."""
    cfg = cfg or DedupeConfig()
    perms = _permutations(cfg.num_perm, cfg.seed)
    buckets: dict[tuple, int] = {}
    kept_sigs: dict[int, np.ndarray] = {}

    for idx, rec in enumerate(records):
        tokens = rec.get(field, "").split()
        sig = minhash(tokens, cfg, perms)
        if sig is None:
            yield rec, None
            continue

        duplicate_of = None
        for key in band_keys(sig, cfg):
            other = buckets.get(key)
            if other is None:
                continue
            # band collision is a candidate, not a verdict: verify the estimate
            est = float(np.mean(kept_sigs[other] == sig))
            if est >= cfg.threshold:
                duplicate_of = other
                break

        if duplicate_of is None:
            for key in band_keys(sig, cfg):
                buckets.setdefault(key, idx)
            kept_sigs[idx] = sig
        yield rec, duplicate_of


def estimate_jaccard(a: list[str], b: list[str], k: int = 5) -> float:
    """Exact shingle Jaccard — for tests and spot checks, not for bulk runs."""

    def shingles(t):
        return {" ".join(t[i : i + k]) for i in range(max(1, len(t) - k + 1))}

    sa, sb = shingles(a), shingles(b)
    if not sa or not sb:
        return 0.0
    return len(sa & sb) / len(sa | sb)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Remove near-duplicate documents.")
    ap.add_argument("--in", dest="inp", required=True)
    ap.add_argument("--out", dest="out", required=True)
    ap.add_argument("--threshold", type=float, default=0.8)
    ap.add_argument("--field", default="text")
    ap.add_argument("--report", dest="report")
    args = ap.parse_args(argv)

    from normalize import iter_jsonl

    cfg = DedupeConfig(threshold=args.threshold)
    kept = dropped = 0
    with open(args.out, "w", encoding="utf-8") as fh:
        for rec, dup_of in dedupe(iter_jsonl(args.inp), cfg, args.field):
            if dup_of is None:
                kept += 1
                fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
            else:
                dropped += 1
                if args.report:
                    pass
    total = kept + dropped
    print(
        f"kept {kept}/{total}, removed {dropped} near-duplicates "
        f"(threshold {cfg.threshold}, {cfg.num_perm} perms)",
        file=sys.stderr,
    )
    if args.report:
        with open(args.report, "w", encoding="utf-8") as fh:
            json.dump(
                {"kept": kept, "removed": dropped, "total": total, "config": cfg.__dict__}, fh, indent=2
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
