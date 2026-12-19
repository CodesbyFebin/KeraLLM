# MLC / WebLLM quantization (browser GPU path)

STATUS: recipe only. Commands follow mlc-llm's documented three-step flow
(convert_weight → gen_config → compile). Model ID must match the pattern the
KeraLLM app expects: KeraLLM-<Tier>-q4f16_1-MLC.

```bash
pip install --pre -U mlc-ai-nightly

mlc_llm convert_weight models/nano/checkpoint/ \
  --quantization q4f16_1 -o dist/KeraLLM-Nano-q4f16_1-MLC/
mlc_llm gen_config models/nano/checkpoint/ \
  --quantization q4f16_1 --conv-template qwen2 \
  -o dist/KeraLLM-Nano-q4f16_1-MLC/
mlc_llm compile dist/KeraLLM-Nano-q4f16_1-MLC/mlc-chat-config.json \
  --device webgpu -o dist/KeraLLM-Nano-q4f16_1-MLC/libs/

# publish: HF repo KeraLLM/KeraLLM-Nano-q4f16_1-MLC + PR to
# mlc-ai/binary-mlc-llm-libs so WebLLM's prebuilt catalog picks it up
```

Reference (verified in the app build): Qwen2.5-0.5B q4f16_1 reports
vram_required_MB=944.62 in WebLLM 0.2.79's catalog — Nano should land at or below that.
