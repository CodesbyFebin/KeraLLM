# Baseline artifacts

The supplied archive has tokenizer files labeled Qwen2.5 0.5B, Llama 3.1 8B,
SmolLM2 360M and GPT-2, plus the three earlier BPE files. All seven loaded and
were measured with tokenizers, with explicit exclusion of special tokens.
See verification/tokenizer-gate-sample.json and tokenizer-gate-corpus.json for
artifact digests and metrics. Qwen3 0.6B is absent and explicitly skipped.
SmolLM2-0.6B is not used. These files are not model weights and no model
inference or licensing verification is implied. The public repo publishes
aggregate measurements only; use approved local artifacts for reproducibility.
