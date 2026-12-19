# KeraLLM LITE

**STATUS: no trained weights yet.** This directory is the artifact contract for the
4B tier (desktop / local inference).

Expected contents after training + quantization phases:

```
models/lite/
├── checkpoint/          # HF safetensors (CPT/SFT/DPO final) — not in git, LFS
├── gguf/                # Q4_K_M, Q6_K, Q8_0
├── onnx/                # q4f16 (+ int8 fallback) for Transformers.js engine
├── mlc/                 # q4f16_1 WebLLM artifacts + mlc-chat-config.json
├── METRICS.md           # KeraBench + browser bench results (measured only)
└── model_card.md        # data provenance (manifest versions), training config hash, license
```

Config: `training/configs/tiers_cpt.yaml#kerallm-lite`
