# KeraLLM Ultimate 4.0 RC2 — inference and offline verification record

Date: 25 Dec 2026 · Branch: `feat/kerallm-ultimate-4.0` (PR #29)
Environment: Linux sandbox, Chromium 158 (Chrome for Testing), Node 24.24.0,
Python 3.12.16, 1.6 GiB memory. Everything below was executed here unless a row
says otherwise.

## 1. Inference and offline checks

| Check | Result | Evidence |
|---|---|---|
| ONNX model persists across an offline reload | **Pass** (persistent browser profile) | After one online generation the model is in `transformers-cache` (5 entries incl. `onnx/model_q4.onnx`); reload with the network disconnected → "Completed · transformers · 10 tokens · 1.9 tok/s", 0 failed requests. |
| Why the live test failed earlier in this sandbox | **Environment quota, not app logic** | Playwright's ephemeral context here grants ~60 MB of Cache API storage: a direct `cache.put` of a 40 MB response succeeds, 90 MB throws `QuotaExceededError` (while `navigator.storage.estimate()` still reports 10 GB). The same 90 MB put succeeds in a persistent profile. The 180 MB ONNX model therefore cannot be cached in the ephemeral context. |
| ONNX cache integrity | **Pass** | Cached `onnx/model_q4.onnx` is 180,581,125 bytes; SHA-256 `eb0d67c7e3b7d40f42d681b5f2eff4cef78968afe3f76c954f987dd870327a2a` equals the Hugging Face LFS digest for the pinned revision. |
| GGUF: pinned 105 MB model, offline after reload | **Pass** | `SmolLM2-135M-Instruct-Q4_K_M.gguf` downloaded in the browser, "gguf: Downloaded, full SHA-256 verified and stored locally"; offline reload → provider `hybrid` → "Completed · wllama" with real generated text. |
| WebGPU / WebLLM | **Not verified** | Chromium with `--enable-unsafe-webgpu` exposes a SwiftShader adapter, but its features are only `subgroups`, `subgroup-size-control` — no `shader-f16`, which WebLLM's q4f16 models need. No hardware GPU in this environment. |
| Malayalam / Manglish generation quality | **Not met by the default ONNX model** | With the default `SmolLM2-135M-Instruct-ONNX` (q4), the English, Malayalam and Manglish prompts all returned the same 7-token English reply "I'm ready to help." at 1.6–2.0 tok/s. The 135M default does not follow Malayalam/Manglish instructions; a Malayalam-capable checkpoint (or the WebLLM Qwen3 path on real GPU) is required. |
| Sarvam Malayalam STT/TTS | **Not verified** | No `SARVAM_API_KEY` in this environment; CI only asserts the 503-when-unconfigured path. |
| Hosted vLLM | **Not verified** | No endpoint or key. |
| GitHub Pages preview | **Built + smoke 10 PASS, not published** | The Pages workflow deploys from `main` only, so a branch preview would replace the live site. A dispatch-only workflow (`preview-artifact.yml`) now builds the same preview, runs the smoke and uploads a zip + SHA256SUMS artifact without deploying. |
| Security exceptions | **1 accepted** | Pillow CVE-2026-137940 (fixed in 13.1.0, not on PyPI); reproduced here only via `ImageMath` (SIGFPE), which the repo and its dependencies never import. |
| Skipped tests | **Reviewed** | 8 studio browser + 1 lab + 1 Python skip; see §3. |

## 2. Regression results (this session)

```
python -m unittest discover -s tests                      # 52 OK, 1 skipped (Redis)
python -m ruff check agents inference training tests scripts   # all checks passed
pnpm typecheck && pnpm test                                # 42 tests, 41 pass, 1 skipped
pnpm build                                                 # exit 0, tree clean
CHROMIUM_PATH=... npx playwright test --config studio/playwright.config.mjs
                                                           # 34 passed, 8 skipped
CHROMIUM_PATH=... node apps/web/github-pages/smoke.mjs     # 10 PASS, 0 FAIL
```

## 3. Skipped-test inventory

| Suite | Skipped test | Reason |
|---|---|---|
| studio | `cowork.spec` — real scheduled task generates with imported GGUF offline | `KERALLM_GGUF_PATH` not set |
| studio | `gguf-benchmark.spec` — pinned 135M GGUF timings | `KERALLM_GGUF_BENCH_PATH` not set |
| studio | `keracore.spec` — real uploaded KeraCore checkpoint | `KERALLM_CORE_ZIP` not set |
| studio | `studio.spec` — live Transformers CPU generation | `KERALLM_LIVE_BROWSER=1` not set |
| studio | `studio.spec` — live multilingual PDF embeddings | `KERALLM_LIVE_BROWSER=1` not set |
| studio | `studio.spec` — live WebLLM Malayalam prompt | `KERALLM_LIVE_WEBGPU=1` and a WebGPU adapter with shader-f16 |
| studio | `studio.spec` — live wllama GGUF offline | `KERALLM_GGUF_PATH` not set |
| studio | `studio.spec` — live pinned GGUF download | `KERALLM_LIVE_GGUF_DOWNLOAD=1` not set |
| lab | `sdk.spec` — hybrid E2E with a real GGUF | `KERALLM_GGUF_PATH` not set |
| Python | `test_redis` | `TEST_REDIS_URL` not set locally (runs in CI) |
| Python | `test_migrations` legacy fixture | SQLite-only fixture; skipped when `TEST_DATABASE_URL` is PostgreSQL |

The pinned GGUF download and the ONNX offline reload were exercised here in a
persistent browser profile (see §1); the Playwright runner uses an ephemeral
context whose ~60 MB Cache API quota in this sandbox is below the 180 MB model.

## 4. Still open before release

1. WebGPU/WebLLM on hardware with `shader-f16` (`live_webgpu=true`).
2. Malayalam/Manglish quality with a Malayalam-capable model (default 135M
   ONNX does not meet it).
3. Sarvam STT/TTS and hosted vLLM with real credentials/endpoints.
4. ONNX live test in CI with a normal browser quota (`live_browser=true`) — the
   app-side offline path is verified here, the runner needs enough quota.
5. apache-arrow + @duckdb/duckdb-wasm stable pair (upstream).
6. Publish: merge → Pages deploy on `main` → tag `v4.0.0` (pre-release with zip +
   SHA256SUMS). A GPG-signed tag needs the maintainer's key.
