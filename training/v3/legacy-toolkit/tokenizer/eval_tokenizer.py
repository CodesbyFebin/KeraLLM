"""Measure how badly a tokenizer mangles Malayalam, before you spend GPU time on it.

The number that matters is not vocabulary size, it is **tokens per Malayalam word**
and **fragmentation** — the share of words that get split into more than one
token. A tokenizer that needs 4 tokens for every Malayalam word costs you 4x the
context, 4x the attention and 4x the training compute for the same text.

Typical results on Malayalam (measure your own, these are orientation only):
  Llama-2 / Mistral BPE, no Indic training ....... ~5-7 tokens/word, 80%+ fragmented
  after adding ~16k Malayalam tokens ............. ~1.6-2.2 tokens/word, <25% fragmented

Usage:
    python eval_tokenizer.py --tokenizer path/to/tokenizer.json \
        --corpus datasets/fixtures/sample_raw.jsonl --report tokenizer_report.json
    python eval_tokenizer.py --train-bpe 16000 --corpus ... # build a candidate first
"""

from __future__ import annotations

import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "datasets", "pipelines"))

from normalize import iter_jsonl, normalize, MALAYALAM_RANGE  # noqa: E402

sys.path.insert(0, HERE)
from bpe_train import as_encoder, pieces_for, vocab_size  # noqa: E402


def is_malayalam_word(word: str) -> bool:
    return any(MALAYALAM_RANGE[0] <= ord(ch) <= MALAYALAM_RANGE[1] for ch in word)


def load_lines(path: str, field: str = "text", limit: int = 2000) -> list[str]:
    out = []
    for _, rec in iter_jsonl(path):
        text = normalize(rec.get(field, ""))
        if text:
            out.append(text)
        if len(out) >= limit:
            break
    return out


def measure(tok, lines: list[str]) -> dict:
    """Return the fertility / fragmentation report for one tokenizer."""
    ml_words = ml_tokens = ml_chars = 0
    fragmented = 0
    longest_piece = ""
    piece_histogram: dict[int, int] = {}
    total_tokens = 0

    enc = as_encoder(tok)
    for line in lines:
        total_tokens += len(enc.encode(line).ids)
        for word in line.split():
            if not is_malayalam_word(word):
                continue
            pieces = pieces_for(enc, word)
            n = len(pieces)
            ml_words += 1
            ml_tokens += n
            ml_chars += len(word)
            if n > 1:
                fragmented += 1
            piece_histogram[n] = piece_histogram.get(n, 0) + 1
            for p in pieces:
                if len(p) > len(longest_piece):
                    longest_piece = p

    if not ml_words:
        return {"error": "no Malayalam words in the sample"}

    return {
        "malayalam_words": ml_words,
        "tokens_per_word": round(ml_tokens / ml_words, 3),
        "chars_per_token": round(ml_chars / max(ml_tokens, 1), 3),
        "fragmented_share": round(fragmented / ml_words, 4),
        "pieces_per_word_histogram": dict(sorted(piece_histogram.items())),
        "longest_piece": longest_piece,
        "vocab_size": vocab_size(tok),
        "tokens_per_line": round(total_tokens / max(len(lines), 1), 2),
    }


def build_candidate(corpus_lines: list[str], vocab_size: int, out_path: str):
    """Train a candidate BPE with the dependency-free trainer in bpe_train.py."""
    from bpe_train import build_tokenizer

    tok, info = build_tokenizer(corpus_lines, vocab_size, out_path)
    print(f"candidate: {info['vocab_size']} vocab, {info['merges']} merges -> {out_path}", file=sys.stderr)
    return tok


def verdict(report: dict) -> str:
    tpw = report.get("tokens_per_word", 99)
    frag = report.get("fragmented_share", 1)
    if tpw <= 2.2 and frag <= 0.30:
        return "good — acceptable for training"
    if tpw <= 3.0 and frag <= 0.50:
        return "workable — expand the vocabulary before a long run"
    return "poor — Malayalam is being shredded; expand the vocabulary first"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Measure Malayalam tokenizer efficiency.")
    ap.add_argument(
        "--tokenizer", action="append", default=[], help="tokenizer.json to evaluate (repeatable)"
    )
    ap.add_argument(
        "--train-bpe", type=int, metavar="VOCAB", help="train a candidate BPE on the corpus and evaluate it"
    )
    ap.add_argument("--out-tokenizer", default=os.path.join(HERE, "candidate_tokenizer.json"))
    ap.add_argument("--corpus", default=os.path.join(HERE, "..", "datasets", "fixtures", "sample_raw.jsonl"))
    ap.add_argument("--limit", type=int, default=2000)
    ap.add_argument("--report")
    args = ap.parse_args(argv)

    try:
        from tokenizers import Tokenizer
    except ImportError:
        print("needs the tokenizers package: pip install tokenizers", file=sys.stderr)
        return 2

    lines = load_lines(args.corpus, limit=args.limit)
    if not lines:
        print(f"no text found in {args.corpus}", file=sys.stderr)
        return 2
    print(f"corpus: {len(lines)} lines, {sum(len(line) for line in lines)} chars", file=sys.stderr)

    results = {}
    for path in args.tokenizer:
        results[os.path.basename(path)] = measure(Tokenizer.from_file(path), lines)

    if args.train_bpe:
        print(f"training a {args.train_bpe}-token BPE candidate…", file=sys.stderr)
        cand = build_candidate(lines, args.train_bpe, args.out_tokenizer)
        results[f"candidate_bpe_{args.train_bpe}"] = measure(cand, lines)

    if not results:
        ap.error("pass --tokenizer or --train-bpe")

    print(f"\n{'tokenizer':32s} {'tok/word':>9s} {'char/tok':>9s} {'fragmented':>11s}  verdict")
    print("-" * 96)
    for name, rep in results.items():
        if "error" in rep:
            print(f"{name:32s}  {rep['error']}")
            continue
        rep["verdict"] = verdict(rep)
        print(
            f"{name:32s} {rep['tokens_per_word']:9.2f} {rep['chars_per_token']:9.2f} "
            f"{rep['fragmented_share']:10.1%}  {rep['verdict']}"
        )

    if args.report:
        with open(args.report, "w", encoding="utf-8") as fh:
            json.dump(
                {"corpus": os.path.abspath(args.corpus), "lines": len(lines), "results": results},
                fh,
                indent=2,
                ensure_ascii=False,
            )
        print(f"\nreport -> {args.report}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
