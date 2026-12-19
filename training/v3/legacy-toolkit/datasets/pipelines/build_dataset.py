"""Build the training corpus: load -> normalise -> filter -> dedupe -> split -> manifest.

Deterministic by construction: the same inputs and the same registry produce the
same split files, byte for byte, because split assignment hashes the document
id rather than sampling.

    python build_dataset.py --registry registry.yaml --out datasets/build \
        --source local-native-ml=datasets/fixtures/sample_raw.jsonl

`--source id=path` overrides a registry path, which is how the self-test runs
the whole pipeline offline on fixtures.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from collections import Counter

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from normalize import NormalizeConfig, normalize, iter_jsonl  # noqa: E402
from filters import FilterConfig, check  # noqa: E402
from dedupe import DedupeConfig, dedupe  # noqa: E402
import manglish  # noqa: E402


def doc_id(text: str, salt: str) -> str:
    return hashlib.sha256((salt + "\x00" + text).encode("utf-8")).hexdigest()


def assign_split(did: str, splits: dict) -> str:
    bucket = int(did[:8], 16) % 1000
    train = int(splits["train"] * 1000)
    valid = train + int(splits["valid"] * 1000)
    if bucket < train:
        return "train"
    if bucket < valid:
        return "valid"
    return "test"


def load_source(src: dict, override_path: str | None, fetch: bool):
    """Yield raw records as {'text': ...} dicts."""
    path = override_path or src.get("path")
    if src["kind"] == "jsonl":
        if not path or not os.path.exists(path):
            print(f"  ! {src['id']}: missing file {path} — skipped", file=sys.stderr)
            return
        for _, rec in iter_jsonl(path):
            yield rec
        return

    if src["kind"] == "hf":
        if not fetch:
            print(f"  ! {src['id']}: needs --fetch (pip install datasets)", file=sys.stderr)
            return
        try:
            from datasets import load_dataset
        except ImportError:
            print("  ! datasets not installed: pip install datasets", file=sys.stderr)
            return
        ds = load_dataset(path, split=src.get("split", "train"), streaming=True)
        for rec in ds:
            yield rec
        return

    print(f"  ! {src['id']}: unknown kind {src['kind']}", file=sys.stderr)


def text_of(rec: dict, field: str, response_field: str | None) -> str:
    if response_field and rec.get(response_field):
        prompt = rec.get(field, "")
        return f"{prompt}\n{rec[response_field]}".strip()
    return rec.get(field, "")


def build(args) -> int:
    with open(args.registry, encoding="utf-8") as fh:
        registry = yaml.safe_load(fh)

    overrides = {}
    for spec in args.source or []:
        sid, _, path = spec.partition("=")
        overrides[sid] = path

    norm_cfg = NormalizeConfig()
    default_profile = args.profile
    filter_cfg = FilterConfig.profile(default_profile)
    if args.min_chars is not None:
        filter_cfg.min_chars = args.min_chars
    dedupe_cfg = DedupeConfig(threshold=args.dedupe_threshold)
    salt = registry.get("splits", {}).get("salt", "kerallm")
    splits_cfg = registry.get("splits", {"train": 0.9, "valid": 0.05, "test": 0.05})

    blacklist = set()
    if args.blacklist and os.path.exists(args.blacklist):
        for _, rec in iter_jsonl(args.blacklist):
            blacklist.add(doc_id(normalize(rec.get("text", ""), norm_cfg), salt))
        print(f"blacklist: {len(blacklist)} held-out documents excluded", file=sys.stderr)

    # ---- stage 1: load + normalise + filter -------------------------------
    candidates = []  # list of (source_id, text)
    per_source = {}
    drop_table = Counter()

    for src in registry.get("sources", []):
        sid = src["id"]
        stats = {"read": 0, "normalised": 0, "filtered": 0, "transliterated": 0, "kept": 0}
        batch = []
        for rec in load_source(src, overrides.get(sid), args.fetch):
            stats["read"] += 1
            raw = text_of(rec, src.get("field", "text"), src.get("response_field"))
            text = normalize(raw, norm_cfg)
            if text != raw:
                stats["normalised"] += 1
            if src.get("transliterate"):
                text = normalize(manglish.transliterate(text), norm_cfg)
                stats["transliterated"] += 1
            profile = src.get("profile", default_profile)
            source_cfg = filter_cfg if profile == default_profile else FilterConfig.profile(profile)
            keep, reason = check(text, source_cfg)
            if not keep:
                drop_table[reason] += 1
                continue
            stats["filtered"] += 1
            did = doc_id(text, salt)
            if did in blacklist:
                drop_table["blacklisted"] += 1
                continue
            batch.append((did, sid, text))
        per_source[sid] = stats
        if src.get("max_docs"):
            batch = batch[: src["max_docs"]]
        candidates.extend(batch)
        print(f"  {sid}: read {stats['read']}, kept {len(batch)}", file=sys.stderr)

    # ---- stage 2: global near-dedupe -------------------------------------
    seen_ids = set()
    unique = []
    for did, sid, text in candidates:
        if did in seen_ids:  # exact duplicate across sources
            drop_table["exact_duplicate"] += 1
            continue
        seen_ids.add(did)
        unique.append({"id": did, "source": sid, "text": text})

    deduped = []
    removed = 0
    for rec, dup_of in dedupe(unique, dedupe_cfg):
        if dup_of is None:
            deduped.append(rec)
        else:
            removed += 1
    print(f"  dedupe: removed {removed} near-duplicates, {len(deduped)} remain", file=sys.stderr)

    # ---- stage 3: split + write ------------------------------------------
    os.makedirs(args.out, exist_ok=True)
    buckets = {"train": [], "valid": [], "test": []}
    for rec in deduped:
        rec["split"] = assign_split(rec["id"], splits_cfg)
        rec["chars"] = len(rec["text"])
        buckets[rec["split"]].append(rec)

    files = {}
    for split, rows in buckets.items():
        path = os.path.join(args.out, f"{split}.jsonl")
        with open(path, "w", encoding="utf-8") as fh:
            for rec in rows:
                fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
        digest = hashlib.sha256(open(path, "rb").read()).hexdigest()
        files[split] = {
            "path": path,
            "docs": len(rows),
            "chars": sum(r["chars"] for r in rows),
            "sha256": digest,
        }

    # ---- stage 4: manifest ----------------------------------------------
    source_chars = Counter()
    for rec in deduped:
        source_chars[rec["source"]] += rec["chars"]
    total_chars = sum(source_chars.values()) or 1

    manifest = {
        "built_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "registry": os.path.abspath(args.registry),
        "configs": {
            "normalize": norm_cfg.fingerprint(),
            "filters": filter_cfg.fingerprint(),
            "dedupe": dedupe_cfg.fingerprint(),
        },
        "sources": per_source,
        "drops": dict(drop_table),
        "outputs": files,
        "mix_achieved": {sid: round(chars / total_chars, 4) for sid, chars in source_chars.items()},
        "totals": {
            "docs": len(deduped),
            "chars": total_chars,
            "approx_tokens": int(total_chars / 4),
        },  # 4 chars/token rule of thumb
        "notes": [
            "approx_tokens is chars/4 — replace with the real tokenizer count after tokenizer/expand_tokenizer.py",
            "splits are hash-assigned, so a re-run never moves a document between train and test",
        ],
    }
    with open(os.path.join(args.out, "manifest.json"), "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2, ensure_ascii=False)

    print("\nbuilt:", file=sys.stderr)
    for split, info in files.items():
        print(f"  {split:5s} {info['docs']:6d} docs  {info['chars']:10d} chars", file=sys.stderr)
    print(f"  manifest -> {os.path.join(args.out, 'manifest.json')}", file=sys.stderr)
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Build the KeraLLM training corpus.")
    ap.add_argument("--registry", default=os.path.join(HERE, "..", "registry.yaml"))
    ap.add_argument("--out", default=os.path.join(HERE, "..", "build"))
    ap.add_argument(
        "--source", action="append", metavar="ID=PATH", help="override a source path (repeatable)"
    )
    ap.add_argument("--fetch", action="store_true", help="allow Hugging Face downloads")
    ap.add_argument("--blacklist", help="jsonl of held-out eval text to exclude")
    ap.add_argument(
        "--profile",
        default="web",
        choices=["web", "chat"],
        help="filter preset (sources can override it in the registry)",
    )
    ap.add_argument("--min-chars", type=int)
    ap.add_argument("--dedupe-threshold", type=float, default=0.8)
    args = ap.parse_args(argv)
    return build(args)


if __name__ == "__main__":
    raise SystemExit(main())
