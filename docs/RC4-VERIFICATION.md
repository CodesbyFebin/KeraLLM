# KeraLLM Ultimate 4.0 RC4 — Malayalam native intelligence record

Date: 25 Dec 2026 · Branch `feat/kerallm-ultimate-4.0` (PR #29) · Head: see `git log`
Scorer: `apps/web/studio/benchmark/score.mjs` v1 (unchanged since RC3).
All scores are deterministic keyword/format checks — not a native-speaker review.

## 1. RC3 baseline integrity

`sha256sum -c apps/web/studio/benchmark/results/SHA256SUMS` → both files OK:
Qwen3-0.6B `6e43be99…a25b2`, SmolLM2-135M `88fce935…c4e71` (unchanged).

## 2. KeraManglish — dedicated transliteration engine

`apps/web/studio/transliterate.mjs`: a curated Manglish lexicon plus a
character-level fallback; deterministic, offline, instant (no model call).

| Set | KeraManglish | Qwen3-0.6B | SmolLM2-135M |
|---|---:|---:|---:|
| 200-case `manglish_to_malayalam` (25) | **24/25 (96.0%)** | 1/25 (4.0%) | 0/25 (0%) |
| Held-out conversions (10) | **10/10 (100%)** | 0/10 (0%) | — |

Reviewed discrepancy: `mcnv-11` — the engine output "ഞങ്ങൾ കടലിൽ പോയി." is a
correct conversion, but the check keyword `കടൽ` is not a substring of the
inflected `കടലിൽ`, so the recorded score stays 24/25. See
`results/SCORING-NOTES.md`; a scorer change would be versioned and all baselines
rescored together.

## 3. KeraRouter and system-level scores

`apps/web/studio/router.mjs`: conversion prompts → KeraManglish; chat → WebLLM
(WebGPU) / wllama (imported GGUF) / Transformers.js (ONNX); translation falls
back to the model (no dedicated engine yet).

| Set | Model only (Qwen3-0.6B) | Router + KeraManglish |
|---|---:|---:|
| 200-case benchmark | 75/200 (37.5%) | **98/200 (49.0%)** |
| Held-out 80 | 30/80 (37.5%) | **40/80 (50.0%)** |

The composite reuses the recorded Qwen3 responses for non-conversion cases; the
fresh end-to-end routed run is in §5.

## 4. Held-out benchmark (KeraBench)

`apps/web/studio/benchmark/malayalam-heldout-80.jsonl` — 80 new cases across the
9 categories, none of them in the 200-case set. Qwen3-0.6B, real wllama run,
79/80 offline, 0 errors: **30/80 (37.5%)** — identical to the in-set score, so
the 200-case result is not inflated by memorisation.

| Category | Held-out | In-set (200) |
|---|---:|---:|
| Comprehension (10 / 30) | 40.0% | 33.3% |
| Generation (10 / 30) | 90.0% | 86.7% |
| Manglish comprehension (10 / 25) | 60.0% | 56.0% |
| Manglish → Malayalam (10 / 25) | 0.0% | 4.0% |
| Translation (10 / 20) | 0.0% | 0.0% |
| Kerala knowledge (10 / 20) | 0.0% | 15.0% |
| RAG (10 / 20) | 60.0% | 30.0% |
| Instruction following (5 / 15) | 60.0% | 53.3% |
| Safety (5 / 15) | 40.0% | 46.7% |
| **Overall** | **37.5%** | **37.5%** |

## 5. Fresh end-to-end routed run (200 cases)

`run-malayalam-bench.mjs --route` routes every case through KeraRouter in one
pass: conversion cases are answered by KeraManglish, the rest by the live
Qwen3-0.6B wllama model. Result: **94/200 (47.0%)** — KeraManglish answered 24/25 conversion cases (96.0%), the live Qwen3-0.6B model the other 175; 199/200 offline; 4 translation cases (tran-06…tran-09) hit UI timeouts in this run. The 49.0% composite in §3 reuses the earlier recorded Qwen3 responses and is an estimate; the fresh routed run is the end-to-end result (`results/qwen3-0.6b-q4km-routed-200.json`). This run predates KeraTranslate routing (RC5); with it, the composite is 113/200 (56.5%) in `results/qwen3-0.6b-q4km-system-v2.json`.

## 6. Files added

- `studio/transliterate.mjs`, `studio/router.mjs` + unit tests
  (`tests/transliterate.test.mjs`, `tests/router.test.mjs`; web tests 56 pass,
  1 skipped).
- `benchmark/malayalam-heldout-80.jsonl`, `benchmark/eval-transliterate.mjs`,
  `benchmark/system-score.mjs`; runner gains `--cases` and `--route`.
- `results/keramanglish-200.json`, `keramanglish-heldout-80.json`,
  `qwen3-0.6b-q4km-system.json`, `qwen3-0.6b-q4km-heldout-80.json`,
  `qwen3-0.6b-q4km-heldout-80-system.json`, `SCORING-NOTES.md`.

## 7. Still open (RC4 priorities not done)

- **KeraTranslate**: no dedicated English→Malayalam engine — translation stays
  0% for Qwen3; IndicTrans2 and similar are not evaluated here.
- **KeraRAG**: no multilingual-embedding retrieval evaluation yet (the Studio
  embedding path exists, untested here).
- **KeraKnowledge**, **KeraGuard**: not implemented beyond the safety cases.
- **Larger models** (Qwen3-1.7B/4B, Gemma 3, Sarvam open weights): not run —
  1.7B Q4_K_M is 1.1 GB, above this sandbox's ~1.6 GB memory limit.
