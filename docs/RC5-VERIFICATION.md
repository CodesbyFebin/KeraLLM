# KeraLLM Ultimate 4.0 RC5 — grounded Malayalam intelligence record

Date: 25 Dec 2026 · Branch `feat/kerallm-ultimate-4.0` (PR #29)
Scorer: `apps/web/studio/benchmark/score.mjs` v1 (unchanged). All scores are
deterministic keyword/format checks — not a native-speaker review.

## 1. KeraTranslate — dedicated English → Malayalam engine

Engine: `Helsinki-NLP/opus-mt-en-ml` exported as int8 ONNX by
`OpenVoiceOS-Model-Exports/opus-mt-en-ml-onnx`, run with onnxruntime greedy
decoding (`apps/web/studio/benchmark/eval-keratranslate.py`).

| Set | KeraTranslate | Qwen3-0.6B |
|---|---:|---:|
| 200-case `translation` (20) | **15/20 (75.0%)** | 0/20 (0%) |
| Held-out translation (10) | **8/10 (80.0%)** | 0/10 (0%) |

The engine translates real sentences correctly ("The cat is on the table." →
"പൂച്ച മേശപ്പുറത്തുണ്ട്.", "I am going to school." → "ഞാൻ സ്കൂളിൽ പോകുന്നു.").
Misses: two are scorer keyword-inflection artefacts (tran-02 `സ്കൂളിൽ` vs
keyword `സ്കൂൾ`; tran-10 `രാജ്യത്തെ` vs `രാജ്യം`; held-out htran-09 likewise) —
see `results/SCORING-NOTES.md`; three are genuine quality misses (tran-17
`ബാറടിക്കുന്നുണ്ട്`, tran-19 `പൂൎവ്വാനന്ദം`, held-out htran-07 `മീനം`).

## 2. KeraRouter update and composite scores

`studio/router.mjs`: `route(prompt, {translate: true})` now sends translation
prompts to `keratranslate`; conversion prompts go to `keramanglish`; the rest
falls back to the model (webllm / wllama / transformers by hardware).

| Set | Qwen3 only | Router + KeraManglish (RC4) | Router + KeraManglish + KeraTranslate (RC5) |
|---|---:|---:|---:|
| 200-case benchmark | 75/200 (37.5%) | 98/200 (49.0%) | **113/200 (56.5%)** |
| Held-out 80 | 30/80 (37.5%) | 40/80 (50.0%) | **48/80 (60.0%)** |

By category (200-case set, RC5 composite): comprehension 33.3%, generation
86.7%, Manglish comprehension 56.0%, Manglish→Malayalam 96.0%, translation
75.0%, Kerala knowledge 15.0%, RAG 30.0%, instruction following 53.3%, safety
46.7%. Targets met: generation, Manglish conversion. Still short: the rest.

## 2b. Fresh end-to-end routed run (RC4, before KeraTranslate)

`results/qwen3-0.6b-q4km-routed-200.json`: KeraRouter sent 25 conversion
cases to KeraManglish (24/25) and 175 to the live Qwen3-0.6B model;
**94/200 (47.0%)**, 199/200 offline, 4 translation cases timed out in the
UI. The RC5 composite (113/200, 56.5%) is an estimate that adds
KeraTranslate's 15/20; a fresh routed run including KeraTranslate is still
to be executed.

## 3. KeraRAG — not completed

The live multilingual PDF-embeddings browser test (`studio.spec.mjs`, model
`Xenova/multilingual-e5-small`, `KERALLM_LIVE_BROWSER=1`) was started in this
sandbox and timed out at 280 s without completing the model download/indexing.
No retrieval-accuracy numbers exist yet; the embedding path is unchanged and
untested here. This stays an open P0.

## 4. KeraKnowledge / KeraGuard

Not implemented. Kerala knowledge remains 15.0% (200-case) / 0% (held-out);
safety 46.7% / 40.0% — the model answers without a grounded corpus or guard.

## 5. Still open

- KeraRAG retrieval evaluation and source-grounded answers.
- KeraKnowledge licensed corpus; KeraGuard abstention/validation.
- Larger models (Qwen3-1.7B/4B, Gemma 3, Sarvam open weights) — memory limit.
- Human review of transliteration/translation accuracy.
