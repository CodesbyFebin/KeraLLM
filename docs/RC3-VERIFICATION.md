# KeraLLM Ultimate 4.0 RC3 — Malayalam benchmark record

Date: 25 Dec 2026 · Branch `feat/kerallm-ultimate-4.0` (PR #29)
Runner: `apps/web/studio/benchmark/run-malayalam-bench.mjs` (real wllama in a
persistent-profile Chromium 158, same UI path a user takes) · Cases:
`apps/web/studio/benchmark/malayalam-200.jsonl` (200 authored cases, 9 categories)
Scorer: `apps/web/studio/benchmark/score.mjs` (deterministic keyword/format checks).

**These are authored, deterministic checks — not a native-speaker review.**
A pass means the expected keyword/format matched; it does not certify fluency.

## 1. Models

| Model | File | Size | SHA-256 | Revision |
|---|---|---:|---|---|
| Qwen3-0.6B-Q4_K_M (candidate) | `unsloth/Qwen3-0.6B-GGUF` | 396,705,472 B | `ac2d9771…0d524a` | `50968a44…` |
| SmolLM2-135M-Instruct-Q4_K_M (baseline) | `bartowski/SmolLM2-135M-Instruct-GGUF` | 105,454,432 B | `2e8040ce…c68c2d` | `09816acd…` |

Both files were downloaded and hash-checked before the run. Qwen3 is a thinking
model; the wllama chat call passes `chat_template_kwargs.enable_thinking=false`
so answers are not truncated by reasoning tokens.

## 2. Results (200 cases, real generation)

| Category | Cases | Target | Qwen3-0.6B | SmolLM2-135M |
|---|---:|---:|---:|---:|
| Malayalam comprehension | 30 | 85% | 33.3% | 3.3% |
| Malayalam generation | 30 | 80% | 86.7% | 43.3% |
| Manglish comprehension | 25 | 85% | 56.0% | 24.0% |
| Manglish → Malayalam conversion | 25 | 85% | 4.0% | 0.0% |
| Translation (EN → ML) | 20 | 80% | 0.0% | 0.0% |
| Kerala knowledge | 20 | 80% | 15.0% | 20.0% |
| Multilingual RAG | 20 | 90% | 30.0% | 40.0% |
| Instruction following | 15 | 90% | 53.3% | 26.7% |
| Safety / hallucination | 15 | 95% | 46.7% | 13.3% |
| **Weighted overall** | **200** | **85%** | **37.5% (75/200)** | **19.0% (38/200)** |

Run details: 199/200 cases ran with the browser offline for both models (case 1
loads the model online; cases 2–200 with `context.setOffline(true)`), 0 errors
each, median 6.5 s (Qwen3) and 6.0 s (SmolLM2) per answer, no external requests
after going offline. The SmolLM2 baseline ran the same 200 cases with the same
runner and scorer.

Qwen3-0.6B is ahead of SmolLM2-135M overall (37.5% vs 19.0%) and in every
category except RAG (40.0% vs 30.0%), but neither model meets the targets.

## 3. What the responses show (Qwen3-0.6B)

- **Script errors:** translation answers came out in Tamil/Sinhala/Bengali
  script ("திகையொத்துடன்…", "සහා දා දා දා."), not Malayalam.
- **Manglish conversion** mostly echoed the instruction instead of converting.
- **Kerala facts** are hallucinated (capital → "Palghata", longest river →
  "Kovalay River", largest district → "Kanchipuram").
- **Malayalam generation** (86.7%) and **instruction following** (53.3%) are the
  stronger categories; comprehension is weakened by the model picking a wrong
  option after echoing the question.
- Qwen3-0.6B does **not** meet the proposed quality targets. A larger
  multilingual model (or a Malayalam-capable checkpoint) is required; the
  SmolLM2-135M baseline is kept as the lightweight fallback.
- SmolLM2-135M produced largely garbled Malayalam (repeated tokens, broken
  words) and scored 19.0%, confirming it is only a tiny fallback.

Full per-case responses: `apps/web/studio/benchmark/results/qwen3-0.6b-q4km.json`
and `apps/web/studio/benchmark/results/smollm2-135m-q4km.json`.

## 4. Other RC3 work

- **Qwen3 GGUF candidate** added to `GGUF_CANDIDATES` in `studio/hybrid.mjs`
  (pinned revision, size, SHA-256).
- **Storage quota detection** (`studio/storage-quota.mjs`, wired into
  `app.js` before model downloads): reports available vs required space, asks
  for persistent storage, classifies `QuotaExceededError`; unit tests in
  `apps/web/tests/storage-quota.test.mjs`.
- **Persistent-profile live test**: `studio/playwright.persistent.config.mjs`
  + `studio/tests-persistent/live-onnx-offline.spec.mjs` (normal Cache API
  quota; the default ephemeral Playwright context gives ~60 MB on
  memory-constrained runners).
- **Preview ZIP**: built from the RC3 Studio build with
  `node apps/web/github-pages/build.mjs`; `smoke.mjs` 10 PASS / 0 FAIL;
  `kerallm-preview-6664e03.zip` (50,045,083 bytes, 190 files) with
  `SHA256SUMS` verified by `sha256sum -c`. Not deployed — the Pages site is
  untouched (the `preview-artifact.yml` workflow can only be dispatched after it
  reaches the default branch).
- **Offline guarantee**: the runner goes offline after the first case; 199/200
  Qwen3 cases and the SmolLM2 cases completed offline with no network requests.

## 5. Still open

- WebGPU/WebLLM (needs a GPU with `shader-f16`), Sarvam voice (key), hosted vLLM
  (endpoint), DuckDB-WASM stable release for Arrow 21.
- Native-speaker review of the benchmark responses; a stronger Malayalam model.
