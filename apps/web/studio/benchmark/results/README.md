# Malayalam benchmark baseline (RC3 → RC4)

Two full runs of the 200 authored cases in `../malayalam-200.jsonl`, using the
real wllama path in a persistent-profile Chromium (same runner, same scorer):

| File | Model | GGUF SHA-256 | Score |
|---|---|---|---:|
| `qwen3-0.6b-q4km.json` | Qwen3-0.6B-Q4_K_M (`unsloth/Qwen3-0.6B-GGUF`, rev `50968a44…`) | `ac2d9771…0d524a` | 75/200 (37.5%) |
| `smollm2-135m-q4km.json` | SmolLM2-135M-Instruct-Q4_K_M (`bartowski/SmolLM2-135M-Instruct-GGUF`, rev `09816acd…`) | `2e8040ce…c68c2d` | 38/200 (19.0%) |

Both files keep **every response, including all failed cases** (125 failures for
Qwen3, 162 for SmolLM2) — this is the RC4 baseline to compare against.
199/200 cases per run executed with the browser offline; 0 errors.

Re-score after a scorer change:

```
node studio/benchmark/rescore.mjs results/qwen3-0.6b-q4km.json
```

Re-run with a new GGUF:

```
node studio/benchmark/run-malayalam-bench.mjs --gguf /path/model.gguf \
  --model-name "Name.gguf" --revision <hf-sha> --sha256 <file-sha> \
  --out results/name.json
```

`SHA256SUMS` pins the two result files. Scores come from deterministic
keyword/format checks (`../score.mjs`) — they are not a native-speaker review.
See `docs/RC3-VERIFICATION.md` for the category table and targets.
