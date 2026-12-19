"""Validate a built corpus before it reaches a GPU.

Checks, in order of how often they actually catch something:
  1. schema / encoding / empty text
  2. exact-duplicate leakage between train, valid and test
  3. near-duplicate leakage (sampled MinHash, so it stays fast)
  4. PII patterns that must not be trained on (phone, e-mail, Aadhaar-like, card-like)
  5. distribution sanity: script ratio, length, per-source share
  6. tokenizer fertility, if a tokenizer.json is supplied

Exit code 1 on any hard failure, so CI can gate on it.

    python validate.py --build datasets/build --tokenizer tokenizer/nano_ml_16k/tokenizer.json
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "pipelines"))

from normalize import iter_jsonl, script_ratio  # noqa: E402
from dedupe import DedupeConfig, minhash, _permutations  # noqa: E402

PHONE_RE = re.compile(r"(?<!\d)(?:\+91[\s-]?)?[6-9]\d{9}(?!\d)")
EMAIL_RE = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.]{2,}\b")
AADHAAR_RE = re.compile(r"(?<!\d)\d{4}\s?\d{4}\s?\d{4}(?!\d)")
CARD_RE = re.compile(r"(?<!\d)(?:\d[ -]?){15,18}\d(?!\d)")


def pii_hits(text: str) -> list[str]:
    hits = []
    if PHONE_RE.search(text):
        hits.append("phone")
    if EMAIL_RE.search(text):
        hits.append("email")
    if AADHAAR_RE.search(text):
        hits.append("aadhaar_like")
    if CARD_RE.search(text):
        hits.append("card_like")
    return hits


def load_split(build_dir: str, split: str):
    path = os.path.join(build_dir, f"{split}.jsonl")
    if not os.path.exists(path):
        return []
    return [rec for _, rec in iter_jsonl(path)]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Validate a built corpus.")
    ap.add_argument("--build", default=os.path.join(HERE, "..", "build"))
    ap.add_argument("--tokenizer", help="tokenizer.json to measure fertility with")
    ap.add_argument(
        "--leakage-sample",
        type=int,
        default=300,
        help="documents per split sampled for the near-duplicate check",
    )
    ap.add_argument("--report", help="write the full report as JSON")
    ap.add_argument("--max-pii-share", type=float, default=0.01)
    args = ap.parse_args(argv)

    splits = {name: load_split(args.build, name) for name in ("train", "valid", "test")}
    failures: list[str] = []
    warnings: list[str] = []
    report: dict = {
        "build": os.path.abspath(args.build),
        "splits": {},
        "failures": failures,
        "warnings": warnings,
    }

    for name, rows in splits.items():
        empties = sum(1 for r in rows if not (r.get("text") or "").strip())
        missing_id = sum(1 for r in rows if not r.get("id"))
        ml_ratio = [script_ratio(r.get("text", ""))[0] for r in rows] or [0]
        lengths = [len(r.get("text", "")) for r in rows] or [0]
        pii = Counter()
        for r in rows:
            for hit in pii_hits(r.get("text", "")):
                pii[hit] += 1

        report["splits"][name] = {
            "docs": len(rows),
            "empty": empties,
            "missing_id": missing_id,
            "malayalam_ratio_mean": round(sum(ml_ratio) / len(ml_ratio), 4),
            "chars_min": min(lengths),
            "chars_mean": int(sum(lengths) / len(lengths)),
            "chars_max": max(lengths),
            "pii": dict(pii),
            "sources": dict(Counter(r.get("source", "?") for r in rows)),
        }
        if empties:
            failures.append(f"{name}: {empties} empty documents")
        if missing_id:
            failures.append(f"{name}: {missing_id} documents without an id")
        pii_share = (sum(pii.values()) / len(rows)) if rows else 0
        if pii_share > args.max_pii_share:
            failures.append(
                f"{name}: PII in {pii_share:.2%} of documents (limit {args.max_pii_share:.0%}) — {dict(pii)}"
            )

    # ---- exact leakage ----
    def ids(rows):
        return {r.get("id") for r in rows if r.get("id")}

    tr, va, te = ids(splits["train"]), ids(splits["valid"]), ids(splits["test"])
    if tr & va:
        failures.append(f"exact leakage train/valid: {len(tr & va)} ids")
    if tr & te:
        failures.append(f"exact leakage train/test: {len(tr & te)} ids")
    report["exact_leakage"] = {"train_valid": len(tr & va), "train_test": len(tr & te)}

    # ---- near-duplicate leakage (sampled) ----
    cfg = DedupeConfig()
    perms = _permutations(cfg.num_perm, cfg.seed)

    def sigs(rows):
        out = []
        for r in rows[: args.leakage_sample]:
            s = minhash(r.get("text", "").split(), cfg, perms)
            if s is not None:
                out.append(s)
        return out

    train_sigs = sigs(splits["train"])
    near = {}
    for name in ("valid", "test"):
        hits = 0
        for s in sigs(splits[name]):
            for t in train_sigs:
                if float((s == t).mean()) >= cfg.threshold:
                    hits += 1
                    break
        near[name] = hits
        if hits:
            warnings.append(f"{name}: {hits} sampled documents look near-duplicate of train")
    report["near_duplicate_leakage_sampled"] = near

    # ---- tokenizer fertility ----
    if args.tokenizer:
        try:
            from tokenizers import Tokenizer

            sys.path.insert(0, os.path.join(HERE, "..", "..", "tokenizer"))
            from bpe_train import as_encoder

            tok = as_encoder(Tokenizer.from_file(args.tokenizer))
            sample = [r["text"] for r in splits["train"][:200]]
            if sample:
                words = sum(len(t.split()) for t in sample)
                tokens = sum(len(tok.encode(t).ids) for t in sample)
                chars = sum(len(t) for t in sample)
                report["tokenizer"] = {
                    "path": args.tokenizer,
                    "tokens_per_word": round(tokens / max(words, 1), 3),
                    "chars_per_token": round(chars / max(tokens, 1), 3),
                    "vocab_size": tok.get_vocab_size(),
                }
        except ImportError:
            warnings.append("tokenizers not installed — fertility check skipped")
        except Exception as exc:  # noqa: BLE001
            warnings.append(f"tokenizer check failed: {exc}")

    # ---- output ----
    print(json.dumps(report, indent=2, ensure_ascii=False))
    if args.report:
        with open(args.report, "w", encoding="utf-8") as fh:
            json.dump(report, fh, indent=2, ensure_ascii=False)

    if failures:
        print(f"\nFAIL — {len(failures)} problem(s):", file=sys.stderr)
        for f in failures:
            print(f"  - {f}", file=sys.stderr)
        return 1
    if warnings:
        print(f"\nOK with {len(warnings)} warning(s):", file=sys.stderr)
        for w in warnings:
            print(f"  - {w}", file=sys.stderr)
    else:
        print("\nOK — no failures, no warnings", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
