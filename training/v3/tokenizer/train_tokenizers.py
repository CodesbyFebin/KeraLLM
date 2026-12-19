#!/usr/bin/env python3
"""Train baseline + KeraLLM tokenizers with the `tokenizers` library.

Trains REAL byte-level BPE tokenizers (not placeholders):
  - baseline-bpe-8k-en   : English-oriented baseline (simulates a vocab without Malayalam)
  - kerallm-bpe-16k      : trained on the cleaned Malayalam corpus (the candidate)
  - kerallm-bpe-32k      : larger-vocab variant for the comparison table

Everything measurable is measured afterwards by tokenizer_eval.py.
"""

import json
import os
from tokenizers import Tokenizer, models, trainers, pre_tokenizers, decoders, Regex

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CORPUS = os.path.join(SCRIPT_DIR, "..", "datasets", "processed", "v1", "ml_clean.parquet")
OUT = os.path.join(SCRIPT_DIR, "trained")
BASE_OUT = os.path.join(SCRIPT_DIR, "baselines")
os.makedirs(OUT, exist_ok=True)
os.makedirs(BASE_OUT, exist_ok=True)


def corpus_iter():
    """Yield text lines for the trainer (keeps memory flat)."""
    import pyarrow.parquet as pq

    for batch in pq.ParquetFile(CORPUS).iter_batches(columns=["text"]):
        for text in batch.column(0).to_pylist():
            for chunk in text.splitlines():
                if chunk.strip():
                    yield chunk


def write_iter():
    os.makedirs(os.path.join(SCRIPT_DIR, "data"), exist_ok=True)
    with open(os.path.join(SCRIPT_DIR, "data", "corpus_lines.txt"), "w", encoding="utf-8") as out:
        for line in corpus_iter():
            out.write(line + "\n")
    return os.path.join(SCRIPT_DIR, "data", "corpus_lines.txt")


# Malayalam grapheme-cluster pre-tokenization: a syllable unit = consonant(s) + vowel signs +
# anusvara/visarga/chillu + ZWNJ/ZWJ. BPE merges then compose syllables into whole words
# instead of fighting UTF-8 byte pairs. Space is absorbed into the following token (GPT-2 style).
MAL_SYLLABLE_SPLIT = r" ?[\u0d00-\u0d7f]+| ?[a-zA-Z]+| ?[0-9]+|\S"


def train_bpe(vocab_size, out_path, name, train_files=None, syllable_aware=False):
    tok = Tokenizer(models.BPE(unk_token="<|unk|>"))
    if syllable_aware:
        tok.pre_tokenizer = pre_tokenizers.Sequence(
            [
                pre_tokenizers.Split(Regex(MAL_SYLLABLE_SPLIT), behavior="isolated"),
                pre_tokenizers.ByteLevel(add_prefix_space=False, use_regex=False),
            ]
        )
    else:
        tok.pre_tokenizer = pre_tokenizers.ByteLevel(add_prefix_space=False)
    tok.decoder = decoders.ByteLevel()
    trainer = trainers.BpeTrainer(
        vocab_size=vocab_size,
        special_tokens=["", "<|unk|>"],
        initial_alphabet=pre_tokenizers.ByteLevel.alphabet(),
        show_progress=False,
    )
    files = train_files or [write_iter()]
    tok.train(files, trainer)
    tok.save(out_path)
    size = os.path.getsize(out_path)
    print(f"trained {name}: vocab={tok.get_vocab_size()} file={size:,}B -> {out_path}")
    return out_path


if __name__ == "__main__":
    # English baseline: byte-BPE trained on the corpus's LATIN-only lines (approximates
    # an English-first tokenizer facing Malayalam text)
    print("materializing corpus lines...")
    corpus_file = write_iter()
    # english-only subset for the baseline
    en_file = os.path.join(SCRIPT_DIR, "data", "corpus_lines_en.txt")
    with open(corpus_file, encoding="utf-8") as f, open(en_file, "w", encoding="utf-8") as g:
        for line in f:
            ml = sum(1 for ch in line if "\u0d00" <= ch <= "\u0d7f")
            if ml == 0 and len(line.strip()) > 20:
                g.write(line)

    results = {}
    results["baseline-bpe-8k-en"] = train_bpe(
        8_000, os.path.join(BASE_OUT, "baseline-bpe-8k-en.json"), "baseline-bpe-8k-en", train_files=[en_file]
    )
    results["kerallm-bpe-16k"] = train_bpe(
        16_000, os.path.join(OUT, "kerallm-bpe-16k.json"), "kerallm-bpe-16k", syllable_aware=True
    )
    results["kerallm-bpe-32k"] = train_bpe(
        32_000, os.path.join(OUT, "kerallm-bpe-32k.json"), "kerallm-bpe-32k", syllable_aware=True
    )
    with open(os.path.join(OUT, "training_report.json"), "w") as f:
        json.dump(
            {"trained": results, "corpus_lines_file": corpus_file, "en_lines_file": en_file}, f, indent=2
        )
    print("done")
