# Browser Inference Benchmark — Protocol (KeraBench-Browser)

Measures the artifacts that matter for the KeraLLM web app (download/kerallm.html):
WebLLM/WebGPU engine, cached models, real token streaming.

## Setup
- Chrome/Edge stable with WebGPU enabled, hardware GPU (not SwiftShader) — record adapter string
- Model: `KeraLLM-Nano-q4f16_1-MLC` (or candidate under test), pre-cached (one warm download)
- Device idle, no other GPU load; laptop on power (record battery/thermal state)

## Metrics (each = median of 3 runs, 2048-token context unless noted)
| Metric | Method |
| --- | --- |
| `tokens_per_sec_webgpu` | stream 256 tokens from a fixed Malayalam prompt; (tokens-1)/generation time from first token |
| `ttft_ms` | time from `engine.chat.completions.create` to first streamed chunk, warm cache |
| `peak_memory_mb` | Chrome Task Manager → GPU process memory delta during 2048-token generation |
| `offline_success` | `navigator.onLine === false` (DevTools offline) after cache warm; full generation completes Y/N |
| `cold_download_mb_per_sec` | uncached model download throughput (network tab total bytes / time) |

## Reference environment (from the KeraLLM 2.0 app build, 2026-12-19)
- Headless Chrome 158, no GPU adapter available in that sandbox: WebLLM could NOT run —
  measured instead with Transformers.js WASM CPU engine + a real trained tiny GPT-2:
  **214.6 tok/s (135M param, q4f16 ONNX, 2-core CPU)** — logged as the CPU-path baseline.
- Numbers for production WebGPU targets: TO BE MEASURED on real hardware.

## Reporting
Results JSON: `results/browser_<model>_<device>.json` with adapter string, Chrome version,
all raw runs + medians. Never report averages of <3 runs; report medians.
