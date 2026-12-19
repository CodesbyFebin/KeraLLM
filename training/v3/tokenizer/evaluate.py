#!/usr/bin/env python3
"""
KeraLLM Tokenizer Evaluation — Malayalam Fragmentation Gate
Measures tokens-per-char, tokens-per-word, percentiles, worst cases across
REAL tokenizer files (Qwen2.5, Qwen3, SmolLM2-360M, Llama-3.1-8B, GPT-2) plus
our locally trained kerallm tokenizers.

Usage:
    python tokenizer/evaluate.py --output results/sample.json
    python tokenizer/evaluate.py --parquet /path/to/corpus.parquet --sentences 1000 --output results/corpus.json
    python tokenizer/evaluate.py --output results/tokenizer_eval.json

§8 fixes applied vs the reference script:
  - --sentences N now LOADS N real sentences from the versioned parquet
    (previously parsed but unused).
  - Unavailable models are handled explicitly (skip with reason) instead of
    crashing on empty results.
  - Worst-fragment print guarded when list is empty.
"""

import argparse
import json
from pathlib import Path

from tokenizers import Tokenizer

REPO = Path(__file__).resolve().parent.parent  # KeraLLM-training/

# ── Test Corpus (authored sample: standard / Manglish / technical /
#    agglutinative / dialectal / numbers — matches the reference spec) ──
SAMPLE_SENTENCES = [
    "മലയാളം ഒരു ദ്രാവിഡ ഭാഷയാണ്",
    "കേരളത്തിന്റെ ഔദ്യോഗിക ഭാഷ മലയാളമാണ്",
    "ഞാൻ കേരളത്തിൽ നിന്നാണ്",
    "അവൻ സ്കൂളിൽ പോകുന്നു",
    "ഇന്ന് കാലം നല്ലതാണ്",
    "മലയാള സാഹിത്യത്തിലെ പ്രധാന കവിയായിരുന്നു കുമാരനാശാൻ",
    "ഈ പ്രശ്നം പരിഹരിക്കാൻ മറ്റൊരു മാർഗ്ഗം കൂടി ഉണ്ട്",
    "മലയാളത്തിലെ കൂട്ടക്ഷരങ്ങൾ വളരെ പ്രധാനമാണ്",
    "അവർ എല്ലാവർക്കും നമസ്കാരം",
    "ഇത് ഒരു വളരെ സങ്കീർണ്ണമായ പ്രശ്നമാണ്",
    # Manglish
    "എനിക്ക് Python code write ചെയ്യാൻ അറിയില്ല",
    "The model training process is very slow in Malayalam",
    "AI മോഡലുകൾ Malayalam-ൽ വളരെ poorly perform ചെയ്യുന്നു",
    "This is a great feature, but it needs Malayalam support",
    # Technical
    "Transformer architecture-ൽ self-attention mechanism ഉപയോഗിക്കുന്നു",
    "Gradient descent algorithm-ൽ learning rate tune ചെയ്യണം",
    "GPU-യിൽ training ചെയ്യുമ്പോൾ VRAM shortage ഉണ്ടാകാം",
    # Long agglutinative words
    "അനാവശ്യമായ പ്രവർത്തനങ്ങൾ ഒഴിവാക്കണം",
    "പ്രതിപാദനങ്ങൾക്കിടയിൽ വ്യത്യാസം ഉണ്ട്",
    "വിദ്യാർത്ഥികളുടെ പഠനപ്രവർത്തനങ്ങൾക്ക് സഹായകരമാണ്",
    "സാമൂഹികമായ മാറ്റങ്ങൾക്ക് കാരണമാകുന്ന ഘടനാപരമായ പ്രശ്നങ്ങൾ",
    # Dialectal / colloquial
    "അതെല്ലാം കഴിഞ്ഞോ? ഇനി വരാമോ?",
    "എന്താ, ഇന്ന് എന്ത് ചെയ്യാമെന്ന്?",
    "ഹേയ്, നാളെ കാണാം",
    # Numbers + Malayalam
    "2024-ൽ കേരളത്തിലെ ജനസംഖ്യ 3.5 കോടിയോളം ആയി",
    "₹1,000-ൽ ഏതാനും പുസ്തകങ്ങൾ വാങ്ങാം",
]

# ── Tokenizer files on disk (downloaded real artifacts; None = deliberately absent) ──
TOKENIZERS = [
    ("qwen3-0.6b.json", "Qwen3 0.6B", "Qwen/Qwen3-0.6B (base repo; instruct shares the file)"),
    ("qwen2.5-0.5b.json", "Qwen2.5 0.5B", "Qwen/Qwen2.5-0.5B-Instruct"),
    ("smollm2-360m.json", "SmolLM2 360M", "HuggingFaceTB/SmolLM2-360M-Instruct"),
    (
        "llama-3.1-8b.json",
        "Llama 3.1 8B",
        "meta-llama/Llama-3.1-8B via NousResearch mirror (ungated copy, same file)",
    ),
    ("gpt2.json", "GPT-2 (baseline)", "openai-community/gpt2"),
    ("kerallm-bpe-16k.json", "KeraLLM BPE 16k", "trained in-repo on ml_clean v1 (syllable-aware)"),
    ("kerallm-bpe-32k.json", "KeraLLM BPE 32k", "trained in-repo on ml_clean v1 (syllable-aware)"),
    ("baseline-bpe-8k-en.json", "EN-only BPE 8k", "trained in-repo on English lines (worst-case control)"),
]


def load_corpus_sentences(n: int, parquet: Path) -> list[str]:
    """Read up to n sentence-like lines from the operator's local corpus."""
    import pyarrow.parquet as pq

    sentences = []
    for batch in pq.ParquetFile(parquet).iter_batches(columns=["text"]):
        for doc in batch.column(0).to_pylist():
            for line in (doc or "").splitlines():
                line = line.strip()
                if 20 <= len(line) <= 300:
                    sentences.append(line)
                    if len(sentences) == n:
                        return sentences
    return sentences


def evaluate_tokenizer(tokenizer, sentences, name: str) -> dict:
    if not sentences or any(not s.strip() for s in sentences):
        raise ValueError("Nonempty sentences required")
    counts = sorted(len(tokenizer.encode(s, add_special_tokens=False).ids) for s in sentences)
    total = sum(counts)
    chars = sum(map(len, sentences))
    words = sum(len(s.split()) for s in sentences)

    def pct(p):
        return counts[round(p * (len(counts) - 1))]

    return {
        "name": name,
        "vocab_size": tokenizer.get_vocab_size(),
        "avg_tokens_per_sentence": round(total / len(sentences), 1),
        "avg_tokens_per_char": round(total / chars, 3),
        "avg_tokens_per_word": round(total / words, 2),
        "p50_tokens": pct(0.5),
        "p95_tokens": pct(0.95),
        "max_tokens": max(counts),
    }


def main():
    import hashlib

    parser = argparse.ArgumentParser(
        description="Local-only tokenizer fragmentation measurement; never exports corpus snippets"
    )
    parser.add_argument(
        "--sentences", type=int, default=None, help="Number of local Parquet lines (or built-in sample lines)"
    )
    parser.add_argument("--parquet", type=Path)
    parser.add_argument("--artifact-root", type=Path, default=REPO / "tokenizer")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.sentences is not None and args.sentences <= 0:
        parser.error("--sentences must be positive")
    if args.parquet:
        requested = args.sentences or 1000
        sentences = load_corpus_sentences(requested, args.parquet)
        if len(sentences) != requested:
            parser.error(f"Requested {requested} corpus lines but found {len(sentences)}")
        corpus = "local corpus sentence-like lines; in-domain for custom tokenizers"
    else:
        requested = args.sentences or len(SAMPLE_SENTENCES)
        if requested > len(SAMPLE_SENTENCES):
            parser.error("Use --parquet for more than the built-in sample")
        sentences = SAMPLE_SENTENCES[:requested]
        corpus = "authored sample; not a proven independent held-out set"
    results, skipped = [], []
    for filename, label, origin in TOKENIZERS:
        path = next(
            (
                p
                for p in (
                    args.artifact_root / "baselines" / filename,
                    args.artifact_root / "trained" / filename,
                )
                if p.is_file()
            ),
            None,
        )
        if path is None:
            skipped.append({"name": label, "reason": "artifact absent"})
            continue
        try:
            tok = Tokenizer.from_file(str(path))
        except Exception:
            skipped.append({"name": label, "reason": "artifact load failed"})
            continue
        row = evaluate_tokenizer(tok, sentences, label)
        row["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        row["origin_claim"] = origin
        results.append(row)
        print(f"{label}: {row['avg_tokens_per_char']} tokens/char, {row['avg_tokens_per_word']} tokens/word")
    if not results:
        parser.error("No loadable tokenizer artifacts")
    report = {
        "corpus": corpus,
        "n_sentences": len(sentences),
        "special_tokens": False,
        "thresholds": {"acceptable": 0.5, "moderate": 0.8},
        "results": results,
        "skipped": skipped,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
