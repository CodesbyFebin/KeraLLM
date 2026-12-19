# Tokenizer fragmentation gate — archive update

Re-executed on the supplied tokenizer files, on 26 authored sample sentences and
1,000 sentence-like lines from supplied cleaned Parquet. No model forward pass,
no token special markers, no distribution of corpus/vocabulary bytes. File
identifiers are SHA-256 in verification/tokenizer-gate-*.json. Model-origin
labels are uploader claims, not an independent licensing/identity audit.

| Tokenizer artifact | Sample tokens/char | Corpus tokens/char | Corpus tokens/word |
|---|---:|---:|---:|
| Qwen2.5 0.5B | 1.024 | 1.294 | 11.78 |
| Llama 3.1 8B | 1.253 | 1.567 | 14.26 |
| SmolLM2 360M | 1.607 | 2.052 | 18.68 |
| GPT-2 | 2.078 | 2.631 | 23.95 |
| KeraLLM 16k | 0.277 | 0.236 | 2.15 |
| KeraLLM 32k | 0.252 | 0.207 | 1.88 |
| English-only BPE | 2.140 | 2.636 | 23.99 |

Qwen3 0.6B artifact absent; no separate Qwen3 measurement or identity claim.
Sample is authored, not certified held-out; corpus is in-domain for KeraLLM.
More efficient tokenization does not establish model quality. Keep the existing
pretrained tokenizer for compatible browser inference until a trained, evaluated
checkpoint with matching embeddings, vocabulary and export artifacts exists.

Reproduce with operator-owned archive files:

    python tokenizer/evaluate.py --artifact-root /path/to/tokenizer --output /tmp/sample.json
    python tokenizer/evaluate.py --artifact-root /path/to/tokenizer --parquet /path/to/ml_clean.parquet --sentences 1000 --output /tmp/corpus.json

Outputs intentionally exclude source snippets and timings for privacy and reproducibility.
