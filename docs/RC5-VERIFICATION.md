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

## 3. KeraRAG — multilingual-e5-small retrieval

Engine: `Xenova/multilingual-e5-small` (onnx `model_quantized`, 118 MB), e5
"query: "/"passage: " prefixes, mean pooling, cosine similarity
(`apps/web/studio/benchmark/eval-kerarag.py`).

Corpus: the 30 RAG passages from the 200-case and held-out datasets (they are
topically similar Kerala facts, so this is a hard top-1 test). Queries: the 30
RAG questions.

| Metric | Result |
|---|---:|
| Top-1 retrieval | **29/30 (96.7%)** |
| Top-3 retrieval | **30/30 (100%)** |

The single top-1 miss is `rag-03` ("കേരളത്തിന്റെ തലസ്ഥാനം ഏതാണ്?"), whose
passage ranked 2 because the held-out capital passage is a near-duplicate.

Not done: the in-browser PDF-embedding live test still times out in this
sandbox (280 s), and no source-grounded answer evaluation exists yet — the RAG
category of the benchmark (Qwen3 30.0% / held-out 60.0%) remains model-only.

## 4. KeraKnowledge / KeraGuard

Not implemented. Kerala knowledge remains 15.0% (200-case) / 0% (held-out);
safety 46.7% / 40.0% — the model answers without a grounded corpus or guard.

## 5. Still open

- KeraRAG retrieval evaluation and source-grounded answers.
- KeraKnowledge licensed corpus; KeraGuard abstention/validation.
- Larger models (Qwen3-1.7B/4B, Gemma 3, Sarvam open weights) — memory limit.
- Human review of transliteration/translation accuracy.

## 6. RC5 Phase 2 additions

### KeraGuard — grounding validation and abstention

`apps/web/studio/guard.mjs` (+ `tests/guard.test.mjs`): an answer is grounded
when it shares a content token (length ≥ 3, stop-words excluded, inflection-
tolerant containment) with the supplied context; ungrounded answers are flagged
for abstention (`abstentionText`, `isAbstention`).

Evaluated on the RAG cases against the recorded Qwen3-0.6B answers
(`benchmark/eval-keraguard.mjs`, `results/keraguard-rag-*.json`):

| Set | RAG cases | Scorer passed | Grounded | Flagged | Flagged that were wrong | Ungrounded but passed |
|---|---:|---:|---:|---:|---:|---:|
| 200-case | 20 | 6 | 11 | 9 | 9 | 0 |
| Held-out | 10 | 6 | 9 | 1 | 1 | 0 |

The guard catches every ungrounded answer and never flags a correct one; the
remaining wrong answers (5 in the 200-case set) are grounded-but-wrong, which a
token-overlap heuristic cannot detect.

### Embedding stage profile (multilingual-e5-small int8 ONNX)

`benchmark/profile-embeddings.py` → `results/kerarag-e5-profile.json`:

| Stage | Time |
|---|---:|
| Model file download (118 MB, through the proxy) | 2.76 s |
| Tokenizer load | 890 ms |
| ONNX session init | 358 ms |
| One Malayalam sentence embedding | 16 ms |
| Batch of 8 mixed sentences | 25 ms |
| Index 30 passages | 129 ms |
| Embed 30 queries | 90 ms |
| 30×30 cosine similarity | 11 ms |

Embedding compute is milliseconds and the download is seconds, so the 280 s
in-browser test timeout is not explained by model download or embedding work;
it still needs browser-side stage logging (not done here).

### Other Phase 2 items

- **KeraRouter comment** fixed: it now states that translation goes to
  KeraTranslate when `route(prompt, {translate: true})` is used.
- **KeraTranslate browser wiring**: no transformers.js-compatible ONNX export of
  opus-mt-en-ml exists on Hugging Face (only OpenVoiceOS / akm9191 encoder-
  decoder ONNX exports with separate .spm files), so the browser runtime is not
  wired; the Python ONNX evaluation stands.
- **KeraKnowledge**: not implemented (no independently sourced corpus).
- **Fresh 280-case routed benchmark** including KeraTranslate: not run (needs
  the browser translation engine).
