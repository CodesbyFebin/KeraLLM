# App compatibility — plugging trained KeraLLM models into the browser application

The web app lives in a separate artifact: **`kerallm.html`** (single-file, KeraLLM 2.0).
This document is the contract between what `training/`+`quantization/` produce and what
the app's Model Hub expects.

## Engine → artifact matrix (as implemented in kerallm.html today)

| App engine | Library (pinned in app) | Artifact needed | How to produce |
| --- | --- | --- | --- |
| ⚡ WebLLM | `@mlc-ai/web-llm@0.2.89` (esm.run) | MLC-compiled model, `model_id` in WebLLM's prebuilt registry **or** custom app-config | `mlc-llm compile` + `mlc_llm convert_weight` + `mlc_llm gen_mlc_chat_config` (see quantization/mlc/) |
| 🧩 Transformers.js | `@huggingface/transformers@4.3.2` (jsdelivr) | HF repo with `onnx/model_q4f16.onnx` (+ fp16/int8 variants), tokenizer files, chat_template | `optimum-cli export onnx` (see quantization/README) |
| 🐺 wllama | `@wllama/wllama@4.1.0` | GGUF URL (Q4_K_M etc.) | `llama-quantize` / `convert_hf_to_gguf.py` (see quantization/gguf/) |
| ☁️ Server | OpenAI-compatible SSE | any vLLM/Ollama endpoint | deployment docs (not in this repo) |

The app already ships with these verified entries (download sizes measured):
`Qwen2.5-0.5B-Instruct-q4f16_1-MLC` (945MB VRAM), `onnx-community/Qwen2.5-0.5B-Instruct`
(q4f16, 483MB), `HuggingFaceTB/SmolLM2-135M-Instruct` (118MB), and GGUFs
(SmolLM2-135M Q4_K_M 105MB, Qwen2.5-0.5B Q4_K_M 491MB).

## Publishing KeraLLM Nano for the app

### 1. GGUF (wllama engine — works everywhere, CPU)

```bash
python llama.cpp/convert_hf_to_gguf.py runs/kerallm-nano-cpt-v1/final --outfile kerallm-nano-f16.gguf
./llama-quantize kerallm-nano-f16.gguf kerallm-nano-q4_k_m.gguf Q4_K_M
```
Upload the Q4 file to a HuggingFace repo; add its resolve-URL to the app's HUB
(`scripts/kerallm2/part3_core.js` → `HUB.wllama`). Verify size < 500MB for mobile.

### 2. ONNX (Transformers.js engine)

```bash
optimum-cli export onnx -m runs/kerallm-nano-cpt-v1/final --task text-generation \
  --framework pt onnx_out/
# then quantize to q4f16:
python -m onnxruntime.quantization.preprocess --input onnx_out/model.onnx --output onnx_out/model-pre.onnx
```
Repo layout the app expects: `onnx/model_q4f16.onnx`, `config.json`,
`tokenizer.json` (with `chat_template`), `generation_config.json`.
The app also needs `dtype: 'q4f16'` in its hub entry.

### 3. MLC/WebLLM (GPU-class path)

```bash
mlc_llm convert_weight runs/kerallm-nano-cpt-v1/final/ -o dist/KeraLLM-Nano-q4f16_1-MLC/ --quantization q4f16_1
mlc_llm gen_config runs/kerallm-nano-cpt-v1/final/ --quantization q4f16_1 --conv-template qwen2 -o dist/KeraLLM-Nano-q4f16_1-MLC/
mlc_llm compile dist/KeraLLM-Nano-q4f16_1-MLC/mlc-chat-config.json --device webgpu -o dist/libs/
```
Then either (a) submit a PR to mlc-ai/binary-mlc-llm-libs so the model ID lands in
WebLLM's prebuilt list (app picks it up with zero code change), or (b) host a custom
`mlc-config.json` and point the app at it (the app reads model ids from its bundled
catalog; custom catalogs require a one-line hub entry).

**Verified in this build:** WebLLM 0.2.79's bundled catalog contains
`Qwen2.5-0.5B-Instruct-q4f16_1-MLC` (944.62MB `vram_required_MB`) — the template your
Nano artifacts should match.

## Tokenizer compatibility

The app's engines each bring their own tokenizer files; nothing in the app hardcodes
a tokenizer. If KeraLLM ships its own tokenizer (`tokenizer/trained/kerallm-bpe-32k.json`),
it must be exported alongside every artifact above (GGUF embeds it; ONNX/MLC need the
files in-repo). Chat template required — the app calls `apply_chat_template`.

## Contract summary

1. Model id naming: `KeraLLM-<Tier>-<quant>-MLC` (WebLLM), `kerallm/<tier>-instruct`
   (HF/ONNX), plain filenames for GGUF.
2. Every artifact must carry `chat_template` — the app streams chat-formatted turns.
3. Max context ≥ 2048 (app truncates history at 10 turns; tiny test models with 256
   ctx hit Gather out-of-bounds — verified failure mode).
4. Test each artifact in the app's Model Hub **download → select → send → stop** flow
   before release; the flow exercises progress, cancellation and abort paths.
