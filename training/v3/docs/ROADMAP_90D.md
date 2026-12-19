# KeraLLM — 90-Day Roadmap (data pipeline → release)

Sequenced exactly as recommended: **dataset engineering → tokenizer & baseline eval →
continued pretraining → instruction tuning → alignment & safety → quantization &
browser integration → benchmarking & release.** Each phase lists what is already done
(in this repo, verified) vs what remains.

## Phase 1 — Dataset engineering (days 1–14)  · *pipeline exists and has run*

Done in this build:
- ✅ Pipeline with all 6 stages (NFC, LID, exact+MinHash dedup, PII, quality) — `datasets/pipelines/pipeline.py`
- ✅ 9/9 ground-truth fixture validation — `datasets/validation/`
- ✅ Versioned Parquet + provenance manifests — `datasets/processed/v1/`
- ✅ `registry.yaml` with license + acquisition tracking

Remaining:
- [ ] Scale corpus: ml.wikipedia full dump (~250MB text) — current run is a 322-article seed
- [ ] Acquire FineWeb-Edu-ml, IndicCorpV2, Sangraha, Aya (blocked in this environment by HF rate limits — see registry)
- [ ] Enrichment: Manglish/transliteration mining (IndicXlit back-transliteration), dialect content, technical vocabulary
- [ ] Contamination screening extension (`screen_contamination.py`) against KeraBench
- [ ] Polars/Dask parallel rewrite for 100M+ document scale (serial MinHash is the current bottleneck)

## Phase 2 — Tokenizer & baseline evaluation (days 10–21, overlaps) · *core finding established*

Done:
- ✅ Eval harness with fertility/fragmentation/chars-per-token on ml/Manglish/code-switch — `tokenizer/eval/`
- ✅ 3 trained tokenizers; **syllable-aware pre-tokenization finding: 26.2 → 1.93 tok/word**
- ✅ ANALYSIS.md with reproduction steps

Remaining:
- [ ] Score Qwen2.5 / Gemma / IndicBERT / Mistral tokenizer.json files (drop into `tokenizer/baselines/`, re-run — HF was rate-limited in this build)
- [ ] Vocab-expansion study: extend Qwen tokenizer with Malayalam syllable merges vs fresh 32k tokenizer
- [ ] Decision doc: Phase-1 models ship with base tokenizer; Phase-2 models with KeraLLM tokenizer (embedding re-train cost)

## Phase 3 — Continued pretraining (days 21–45) · *configs authored, not run*

Done:
- ✅ `training/pretrain/train_cpt.py` + tier configs (Nano full-FT, Mini FSDP, Lite/Core LoRA-QLoRA) + DeepSpeed ZeRO-2

Remaining:
- [ ] Secure compute (see FUNDING_BRIEF.md — target ≤5,000 GPU-hours for Nano+Mini to stay under auto-approval)
- [ ] Baseline eval of base models on KeraBench before CPT (pre/post deltas)
- [ ] Run Nano CPT → MLflow tracking → checkpoints to models/nano/
- [ ] GPU-hours/GPU-billion-token calibration (current YAML numbers are estimates to calibrate on run 1)

## Phase 4 — Instruction fine-tuning (days 40–60)

Done:
- ✅ `training/sft/train_sft.py` (TRL SFTTrainer)

Remaining:
- [ ] SFT dataset construction: Aya-ml + KeraBench-style synthetic instructions (write in `datasets/sft/`)
- [ ] Malayalam chat-template decisions (system prompts, language routing)
- [ ] SFT run per tier + eval

## Phase 5 — Alignment & safety (days 55–70)

Done:
- ✅ `training/alignment/train_dpo.py` (TRL DPOTrainer)
- ✅ KeraBench safety/bias tasks authored

Remaining:
- [ ] Preference data collection from SFT outputs (safety_bias task rubric as source)
- [ ] DPO run; re-run safety eval before/after
- [ ] External red-team pass on Malayalam refusal quality

## Phase 6 — Quantization & browser integration (days 65–80) · *recipes documented*

Done:
- ✅ App compatibility contract (GGUF/ONNX/MLC) verified against the app's engines — `docs/APP_COMPATIBILITY.md`
- ✅ Browser bench protocol — `benchmarks/kerabench/browser_bench.md`

Remaining:
- [ ] Actual GGUF/ONNX/MLC conversion runs (need trained checkpoints)
- [ ] App hub entries + end-to-end test in kerallm.html (download → select → send → stop flow)
- [ ] WebGPU tok/s + memory + offline measurements on real hardware (CPU baseline measured: 214.6 tok/s, 135M ONNX)

## Phase 7 — Benchmarking & release (days 75–90)

Done:
- ✅ KeraBench harness (runs offline) + 55 seed items across 11 tasks + example scored run

Remaining:
- [ ] Scale KeraBench to 200–500 items/task (paid authoring — see funding brief)
- [ ] Full model report: KeraBench + LM Evaluation Harness tasks + tokenizer metrics
- [ ] HF model cards with measured numbers only; license review; app release
