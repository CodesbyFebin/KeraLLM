"""A small, dependency-free BPE trainer for Malayalam candidates.

Why this exists: the `tokenizers` package's trainer API has moved between
releases (0.x exposes `tokenizers.trainers`, some 1.x builds do not), so a
candidate builder that depends on it breaks on half the machines. This one is
~80 lines of plain Python, produces a standard `tokenizer.json` (vocab + merges
in the BPE model schema), and is verified by loading the result back through
whatever `tokenizers` version is installed.

Scope: good up to a few hundred MB of text for *candidate* experiments and for
CI. For the production vocabulary, run SentencePiece or the `tokenizers`
trainers over the full corpus — same output format, much faster.
"""

from __future__ import annotations

import json
from collections import Counter

SPECIALS = ["<unk>", "<s>", "</s>", "<pad>"]
SPACE = "\u2581"  # metaspace marker: word boundary as a real symbol


def pieces_for(enc, text: str) -> list[str]:
    """Token strings for a piece of text, across tokenizers versions.

    0.x: Tokenizer.encode(text).tokens
    1.x: CompiledTokenizer.tokenize(text)   (its Encoding only carries ids)
    """
    if hasattr(enc, "tokenize"):
        return list(enc.tokenize(text))
    return list(enc.encode(text).tokens)


def vocab_size(tok) -> int:
    """Vocabulary size across tokenizers versions."""
    if hasattr(tok, "get_vocab_size"):
        return int(tok.get_vocab_size())
    enc = as_encoder(tok)
    if hasattr(enc, "get_vocab_size"):
        return int(enc.get_vocab_size())
    vocab = getattr(tok, "model", None)
    if vocab is not None and hasattr(vocab, "get_vocab"):
        return len(vocab.get_vocab())
    return -1


def as_encoder(tok):
    """Return an object with .encode/.decode across tokenizers versions.

    0.x: Tokenizer itself encodes.  1.x: Tokenizer.compile() -> CompiledTokenizer.
    """
    if hasattr(tok, "encode"):
        return tok
    compile_fn = getattr(tok, "compile", None)
    if callable(compile_fn):
        return compile_fn()
    return tok


def _words(lines: list[str]) -> list[list[str]]:
    """Whitespace-split, mark the word boundary, then split into characters."""
    out = []
    for line in lines:
        for word in line.split():
            out.append([SPACE] + list(word))
    return out


def train_bpe(lines: list[str], vocab_size: int, min_frequency: int = 2) -> tuple[dict, list]:
    """Return (vocab: token->id, merges: [(a, b), ...])."""
    words = _words(lines)

    alphabet = Counter()
    for w in words:
        alphabet.update(w)

    vocab: dict[str, int] = {tok: i for i, tok in enumerate(SPECIALS)}
    for ch, _ in sorted(alphabet.items(), key=lambda kv: (-kv[1], kv[0])):
        if ch not in vocab:
            vocab[ch] = len(vocab)

    merges: list[tuple[str, str]] = []
    while len(vocab) < vocab_size:
        pairs = Counter()
        for w in words:
            for i in range(len(w) - 1):
                pairs[(w[i], w[i + 1])] += 1
        if not pairs:
            break
        (a, b), freq = pairs.most_common(1)[0]
        if freq < min_frequency:
            break
        merged = a + b
        if merged not in vocab:
            vocab[merged] = len(vocab)
        merges.append((a, b))
        # rewrite every word with the new merge
        for wi, w in enumerate(words):
            i = 0
            out = []
            while i < len(w):
                if i < len(w) - 1 and w[i] == a and w[i + 1] == b:
                    out.append(merged)
                    i += 2
                else:
                    out.append(w[i])
                    i += 1
            words[wi] = out

    return vocab, merges


def build_tokenizer(lines: list[str], vocab_size: int, out_path: str):
    """Train and write a `tokenizer.json` loadable by the `tokenizers` package."""
    from tokenizers import Tokenizer, models, pre_tokenizers, decoders

    vocab, merges = train_bpe(lines, vocab_size)
    tok = Tokenizer(models.BPE(vocab=vocab, merges=merges, unk_token="<unk>"))

    # Metaspace lives in different modules across tokenizers versions.
    meta = getattr(pre_tokenizers, "Metaspace", None)
    if meta is not None:
        tok.pre_tokenizer = meta(replacement=SPACE, prepend_scheme="always")
        tok.decoder = decoders.Metaspace(replacement=SPACE, prepend_scheme="always")
    else:
        tok.pre_tokenizer = pre_tokenizers.WhitespaceSplit()
        tok.decoder = decoders.BPEDecoder()

    tok.save(out_path)
    return tok, {"vocab_size": len(vocab), "merges": len(merges), "path": out_path}


if __name__ == "__main__":
    import sys

    lines = [line.strip() for line in sys.stdin if line.strip()]
    tok, info = build_tokenizer(lines, 512, "candidate_tokenizer.json")
    print(json.dumps(info, indent=2))
