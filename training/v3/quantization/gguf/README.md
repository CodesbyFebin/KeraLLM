# GGUF quantization (wllama / llama.cpp path)

STATUS: recipe only — run after checkpoints exist. Commands follow llama.cpp's
documented workflow (convert_hf_to_gguf.py + llama-quantize); verify flags against
the llama.cpp version you use.

```bash
git clone https://github.com/ggml-org/llama.cpp && cd llama.cpp
pip install -r requirements.txt

# 1. convert HF checkpoint to f16 GGUF
python convert_hf_to_gguf.py models/nano/checkpoint --outfile ../kerallm-nano-f16.gguf

# 2. quantize (wllama-friendly sizes: stay <= ~500MB for mobile)
./llama-quantize kerallm-nano-f16.gguf kerallm-nano-q4_k_m.gguf Q4_K_M
./llama-quantize kerallm-nano-f16.gguf kerallm-nano-q8_0.gguf    Q8_0
```

Quality gates before publishing:
- [ ] perplexity delta f16→Q4_K_M < 0.05 (llama-perplexity on held-out ml text)
- [ ] round-trip generation smoke test in wllama (the app's engine)
- [ ] KeraBench offline score within 1 point of the f16 model
