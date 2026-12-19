# Training update tracker

- Done: 111-file local-first ecosystem in PR #3, existing inference/runtime,
  dashboard, notebooks, registry and privacy gates.
- Done: expand KeraBench from 69 to 104 unique authored items (97 model-facing,
  seven external browser/tokenizer specifications). Native review pending.
- Done: real local rerun of seven supplied tokenizers (26 authored sentences,
  1,000 supplied corpus lines), with absent Qwen3 artifact marked skipped.
- Done: supplementary BLEU, chrF, F1 report with primary harness task scoring.
  Example predictions cover 20/104 items, not a trained model leaderboard.
- Code available, not run: local-weight perplexity evaluation (no checkpoint).
- Pending: independent benchmark review, model weights, GPU training,
  tokenizer/embedding migration, model-level evaluation and deployment.
- Pending: live browser model generation, validated Malayalam ASR/TTS, hosted
  multi-tenant notebook/GPU infrastructure.
