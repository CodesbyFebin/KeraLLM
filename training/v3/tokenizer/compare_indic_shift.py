"""Measure actual Indic Shift and operator-supplied HF tokenizer artifacts.

The official Indic Shift wrapper is required for its reversible transform.
Do not load its tokenizer.json directly into the existing model runtime.
"""
import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path

import indic_shift
from tokenizers import Tokenizer
from evaluate import SAMPLE_SENTENCES, load_corpus_sentences


def measure(name, encode, decode, vocab, texts):
    counts = []
    exact = 0
    for text in texts:
        ids = encode(text)
        counts.append(len(ids))
        exact += int(decode(ids) == text)
    counts.sort()
    total = sum(counts)
    chars = sum(map(len, texts))
    words = sum(len(text.split()) for text in texts)
    return {
        "name": name, "vocab_size": vocab, "tokens": total,
        "tokens_per_character": round(total / chars, 6),
        "tokens_per_word": round(total / words, 6),
        "p50_tokens": counts[round((len(counts) - 1) * 0.5)],
        "p95_tokens": counts[round((len(counts) - 1) * 0.95)],
        "exact_roundtrips": exact,
    }


def compare(texts, baselines=()):
    if not texts or any(not isinstance(text, str) or not text.strip() for text in texts):
        raise ValueError("Nonempty text samples required")
    results = []
    for name in ("131k", "262k"):
        tokenizer = indic_shift.load(name)
        row = measure("Indic Shift " + name, tokenizer.encode, tokenizer.decode, tokenizer.vocab_size, texts)
        if row["exact_roundtrips"] != len(texts):
            raise ValueError("Indic Shift round-trip failed")
        row["tokenizer_sha256"] = hashlib.sha256(indic_shift.data_path(name).read_bytes()).hexdigest()
        results.append(row)
    for path in baselines:
        path = Path(path).resolve(strict=True)
        if path.suffix.lower() != ".json" or not path.is_file():
            raise ValueError("Use local tokenizer.json artifacts")
        tokenizer = Tokenizer.from_file(str(path))
        row = measure(path.name, lambda text: tokenizer.encode(text, add_special_tokens=False).ids,
                      tokenizer.decode, tokenizer.get_vocab_size(), texts)
        row["tokenizer_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        results.append(row)
    return {
        "kind": "kerallm-tokenizer-comparison-v1",
        "indic_shift_version": importlib.metadata.version("indic-shift"),
        "tokenizers_version": importlib.metadata.version("tokenizers"),
        "sentences": len(texts),
        "characters": sum(map(len, texts)),
        "words": sum(len(text.split()) for text in texts),
        "results": results,
        "limitations": "Token counts and exact text round trips only; different vocabulary sizes, no model quality, speed or training claims.",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parquet", type=Path)
    parser.add_argument("--sentences", type=int)
    parser.add_argument("--baseline", action="append", type=Path, default=[])
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    n = args.sentences if args.sentences is not None else (1000 if args.parquet else len(SAMPLE_SENTENCES))
    if not 1 <= n <= 10000:
        parser.error("Use 1–10,000 sentences")
    texts = load_corpus_sentences(n, args.parquet) if args.parquet else SAMPLE_SENTENCES[:n]
    if len(texts) != n:
        parser.error(f"Requested {n} samples, found {len(texts)}")
    result = compare(texts, args.baseline)
    result["sample_scope"] = "Local in-domain corpus lines; not held-out." if args.parquet else "Authored sample; not held-out."
    # Preserve corpus identity without exporting private sentences or their individual hashes.
    if args.parquet:
        h = hashlib.sha256()
        with args.parquet.open("rb") as file:
            for chunk in iter(lambda: file.read(1024 * 1024), b""):
                h.update(chunk)
        result["corpus_sha256"] = h.hexdigest()
    if args.output.resolve() in {p.resolve() for p in args.baseline} or (args.parquet and args.output.resolve() == args.parquet.resolve()):
        parser.error("Output must not overwrite an input")
    args.output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
