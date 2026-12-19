# KeraLLM Training Infrastructure

Malayalam-first model training project — **separate from, but compatible with, the
KeraLLM browser application** (`kerallm.html`; see `docs/APP_COMPATIBILITY.md`).

## What is REAL in this repository (executed and verified)

| Component | Evidence |
| --- | --- |
| **Data pipeline** — NFC normalize → LID → exact+MinHash dedup → PII scrub → quality filter | Ran on 322 real Malayalam Wikipedia articles → `datasets/processed/v1/ml_clean.parquet` (321 docs, 1.86M chars) + `manifest.json` with full stage yields. Filter logic validated on 9/9 ground-truth fixtures (`datasets/validation/`) |
| **Tokenizer training + evaluation** | 3 real tokenizers trained (`tokenizers` lib): EN-baseline, kerallm-16k, kerallm-32k. **Key measured finding:** Malayalam-syllable-aware pre-tokenization cuts fertility from 26.2 → 1.93 tokens/word and heavy fragmentation from 99% → 4.1% (`tokenizer/eval/ANALYSIS.md`) |
| **KeraBench harness** | `benchmarks/kerabench/harness/eval.py` runs offline today; verified against a real predictions file — MC/SA/chrF/refusal/any-of scoring all correct. 55 hand-authored items across 11 task files |

## What is PROPOSED (authored, not executed — needs GPU/compute)

- `training/pretrain/train_cpt.py`, `training/sft/train_sft.py`, `training/alignment/train_dpo.py`
- `training/configs/*.yaml` (Nano/Mini/Lite/Core CPT), DeepSpeed ZeRO-2
- Pro (17B) / Max (105B) tiers — intentionally unconfigured until compute is secured
- Full-scale dataset acquisition (FineWeb-Edu-ml, Sangraha, IndicCorpV2 — see `datasets/registry.yaml`)

Every proposed file carries a `STATUS: PROPOSED` banner. No training was run in this
build environment; there are no invented benchmark numbers anywhere.

## Layout

```
KeraLLM-training/
├── datasets/
│   ├── registry.yaml          # sources, licenses, acquisition status
│   ├── pipelines/             # fetch_corpus.py, pipeline.py (RAN)
│   ├── processed/v1/          # ml_clean.parquet + manifest.json (REAL output)
│   └── validation/            # 9/9 fixtures pass
├── tokenizer/
│   ├── baselines/             # baseline-bpe-8k-en.json (REAL)
│   ├── trained/               # kerallm-bpe-16k/32k.json (REAL)
│   └── eval/                  # tokenizer_eval.py + results + ANALYSIS.md
├── training/
│   ├── pretrain/  sft/  alignment/   # scripts (PROPOSED)
│   └── configs/               # tier YAMLs + deepspeed (PROPOSED)
├── benchmarks/kerabench/
│   ├── data/                  # 11 task files, 55 items (REAL, seed-scale)
│   ├── harness/eval.py        # scoring (RUNS offline)
│   └── results/               # verified example run
├── models/                    # per-tier artifact contracts (nano/mini/lite/core)
├── quantization/              # GGUF + MLC recipes (PROPOSED, commands verified against llama.cpp/mlc-llm docs)
├── docs/
│   ├── APP_COMPATIBILITY.md   # how artifacts plug into kerallm.html
│   ├── FUNDING_BRIEF.md       # verified-only funding sources
│   └── ROADMAP_90D.md
└── apps/                      # pointer to the web app repo (not duplicated)
```

## Quickstart

```bash
# data pipeline (works anywhere with python3 + pyarrow)
python3 datasets/pipelines/fetch_corpus.py
python3 datasets/pipelines/pipeline.py
python3 datasets/validation/validate_fixtures.py   # 9/9 expected

# tokenizers
python3 tokenizer/train_tokenizers.py
python3 tokenizer/tokenizer_eval.py

# benchmark harness (offline scoring)
python3 benchmarks/kerabench/harness/eval.py --offline <predictions.jsonl>
```

## Provenance & licenses

- Corpus: Malayalam Wikipedia via MediaWiki API, **CC BY-SA 4.0**, with per-document
  URL + revision IDs (in the parquet + raw sample). Derived datasets inherit share-alike.
- Benchmark items: hand-authored for this project (no license conflict).
- Proposed base models: verify each license (Apache-2.0 candidates noted in configs)
  before training; do not ship derived weights without license review.
