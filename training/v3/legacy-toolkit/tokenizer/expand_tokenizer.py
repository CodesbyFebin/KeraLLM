"""Plan (and optionally apply) a Malayalam vocabulary expansion.

The flow is deliberately conservative:

  1. measure the base tokenizer on your corpus      (tokens/word, fragmentation)
  2. mine candidate Malayalam subwords from the corpus
  3. drop anything the base already has, and anything that is a single character
  4. rank by frequency, keep the top N
  5. re-measure with the additions applied — the only number that matters
  6. write tokenizer.json + tokenizer_plan.json, and print the exact transformers
     call that resizes the embedding matrix

Nothing here guesses at quality: if step 5 does not improve tokens/word, the plan
tells you so and you should not ship it.

    python expand_tokenizer.py --base path/to/tokenizer.json \
        --corpus datasets/fixtures/sample_raw.jsonl --add 16000 --apply
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "datasets", "pipelines"))

from normalize import iter_jsonl, normalize, MALAYALAM_RANGE  # noqa: E402
from bpe_train import as_encoder, pieces_for, vocab_size, train_bpe  # noqa: E402

EMBED_SNIPPET = """\
# run once, after writing the expanded tokenizer:
from transformers import AutoModelForCausalLM, AutoTokenizer
import torch

tok = AutoTokenizer.from_pretrained("{out_dir}")
model = AutoModelForCausalLM.from_pretrained("{base_model}", torch_dtype=torch.bfloat16)
model.resize_token_embeddings(len(tok))          # new rows are randomly initialised
# do not freeze them: a short continued-pretraining run is what teaches the new rows
"""


def load_lines(path: str, limit: int) -> list[str]:
    out = []
    for _, rec in iter_jsonl(path):
        t = normalize(rec.get("text", ""))
        if t:
            out.append(t)
        if len(out) >= limit:
            break
    return out


def fertility(tok, lines: list[str]) -> dict:
    enc = as_encoder(tok)
    words = tokens = frag = 0
    for line in lines:
        for w in line.split():
            if not any(MALAYALAM_RANGE[0] <= ord(c) <= MALAYALAM_RANGE[1] for c in w):
                continue
            n = len(pieces_for(enc, w))
            words += 1
            tokens += n
            frag += n > 1
    return {
        "malayalam_words": words,
        "tokens_per_word": round(tokens / max(words, 1), 3),
        "fragmented_share": round(frag / max(words, 1), 4),
    }


def existing_vocab(tok) -> set[str]:
    for getter in ("get_vocab",):
        fn = getattr(tok, getter, None)
        if callable(fn):
            return set(fn().keys())
    model = getattr(tok, "model", None)
    if model is not None and hasattr(model, "get_vocab"):
        return set(model.get_vocab().keys())
    return set()


def _is_clean_malayalam_piece(tok: str) -> bool:
    """Only letters and combining marks, all Malayalam. No punctuation, no digits,
    no word-boundary marker — a token like "ു." steals a match and makes things worse."""
    if not tok:
        return False
    for ch in tok:
        cp = ord(ch)
        if not (MALAYALAM_RANGE[0] <= cp <= MALAYALAM_RANGE[1]):
            return False
        if unicodedata.category(ch)[0] not in ("L", "M"):
            return False
    return True


def mine(corpus: list[str], target: int, min_len: int = 2, max_len: int = 14) -> list[str]:
    """Train a corpus BPE and keep clean Malayalam pieces, ranked by how many
    tokens they save (frequency x length), which is the quantity that matters."""
    vocab, _merges = train_bpe(corpus, max(target * 3, 1024), min_frequency=2)
    pieces = [
        t
        for t in vocab
        if t not in ("<unk>", "<s>", "</s>", "<pad>")
        and min_len <= len(t) <= max_len
        and _is_clean_malayalam_piece(t)
    ]

    freq: dict[str, int] = {}
    for line in corpus:
        for w in line.split():
            if not _is_clean_malayalam_piece(w):
                continue
            for i in range(len(w)):
                for j in range(i + min_len, min(len(w), i + max_len) + 1):
                    piece = w[i:j]
                    freq[piece] = freq.get(piece, 0) + 1

    # a piece is only worth a slot if it actually occurs, and longer pieces save more
    scored = [(p, freq.get(p, 0) * (len(p) - 1)) for p in pieces if freq.get(p, 0) > 1]
    scored.sort(key=lambda x: (-x[1], -len(x[0])))
    return [p for p, _ in scored]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Plan a Malayalam vocabulary expansion.")
    ap.add_argument("--base", required=True, help="base tokenizer.json")
    ap.add_argument("--corpus", required=True)
    ap.add_argument("--add", type=int, default=16000, help="tokens to add (default 16000)")
    ap.add_argument("--limit", type=int, default=20000, help="corpus lines to mine from")
    ap.add_argument("--out-dir", default=os.path.join(HERE, "expanded"))
    ap.add_argument("--base-model", default="Qwen/Qwen3-0.6B")
    ap.add_argument("--apply", action="store_true", help="write the expanded tokenizer")
    ap.add_argument("--report", default=None)
    args = ap.parse_args(argv)

    try:
        from tokenizers import Tokenizer
    except ImportError:
        print("needs the tokenizers package: pip install tokenizers", file=sys.stderr)
        return 2

    corpus = load_lines(args.corpus, args.limit)
    if not corpus:
        print("empty corpus", file=sys.stderr)
        return 2

    base = Tokenizer.from_file(args.base)
    base_vocab = vocab_size(base)  # capture before add_tokens mutates it
    before = fertility(base, corpus)
    have = existing_vocab(base)
    print(
        f"base: {vocab_size(base)} vocab · {before['tokens_per_word']} tokens/word · "
        f"{before['fragmented_share']:.1%} fragmented",
        file=sys.stderr,
    )

    candidates = mine(corpus, args.add)
    additions = [c for c in candidates if c not in have][: args.add]
    print(f"mined {len(candidates)} candidates, {len(additions)} are new to the base", file=sys.stderr)

    if not additions:
        print("nothing to add — the base already covers this corpus", file=sys.stderr)

    # ---- apply and re-measure -------------------------------------------
    after = None
    actually_added = None
    out_path = None
    if args.apply and additions:
        os.makedirs(args.out_dir, exist_ok=True)
        try:
            base.add_tokens(additions)
        except TypeError:
            from tokenizers import AddedToken

            base.add_tokens([AddedToken(t) for t in additions])
        out_path = os.path.join(args.out_dir, "tokenizer.json")
        base.save(out_path)
        reloaded = Tokenizer.from_file(out_path)
        after = fertility(reloaded, corpus)
        actually_added = vocab_size(reloaded) - base_vocab
        print(
            f"after: {vocab_size(reloaded)} vocab (+{actually_added} really new) · "
            f"{after['tokens_per_word']} tokens/word · "
            f"{after['fragmented_share']:.1%} fragmented",
            file=sys.stderr,
        )

    plan = {
        "base_tokenizer": os.path.abspath(args.base),
        "corpus": os.path.abspath(args.corpus),
        "corpus_lines": len(corpus),
        "base_vocab_size": base_vocab,
        "requested_additions": args.add,
        "planned_additions": len(additions),
        "actually_added": actually_added,
        "sample_additions": additions[:40],
        "before": before,
        "after": after,
        "improvement_tokens_per_word": (
            round(before["tokens_per_word"] - after["tokens_per_word"], 3) if after else None
        ),
        "written": out_path,
        "next_steps": [
            "resize the embedding matrix (snippet below)",
            "continued-pretrain long enough for the new rows to converge — expect 1-3B tokens",
            "re-run tokenizer/eval_tokenizer.py on the held-out corpus to confirm the gain",
        ],
        "transformers_snippet": EMBED_SNIPPET.format(out_dir=args.out_dir, base_model=args.base_model),
    }

    print(
        json.dumps(
            {k: v for k, v in plan.items() if k != "transformers_snippet"}, indent=2, ensure_ascii=False
        )
    )
    print("\n" + EMBED_SNIPPET.format(out_dir=args.out_dir, base_model=args.base_model))

    if args.report:
        with open(args.report, "w", encoding="utf-8") as fh:
            json.dump(plan, fh, indent=2, ensure_ascii=False)
        print(f"plan -> {args.report}", file=sys.stderr)

    if after and after["tokens_per_word"] >= before["tokens_per_word"]:
        print(
            "\nWARNING: the additions did not reduce tokens/word on this corpus. "
            "Do not ship this vocabulary.",
            file=sys.stderr,
        )
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
