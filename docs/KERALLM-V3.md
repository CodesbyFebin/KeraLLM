# KeraLLM 3.0 integration and verification

## Shipped in this branch

- Local-first KeraChat retains the existing WebLLM, Transformers.js, wllama,
  Chrome Prompt API and explicit cloud gateway. No simulated assistant responses.
- KeraLearn: authored Malayalam letters, vocabulary and grammar examples;
  scored offline practice, stored locally.
- KeraCreate: format/language/brief composer routed through real KeraChat.
- KeraVoice: selectable prompt roles, browser Malayalam dictation (potential
  external speech service, explicit confirmation), installed local Malayalam
  TTS for text/replies. Not a full-duplex voice server.
- KeraLab: local JSON/JSONL/CSV import, Python/WASM code cells, stop/timeout,
  persisted notebook/results, execution history, Jupyter code import/export.
  Imported notebooks are never executed automatically. Users must trust code.
  Pyodide is not a security boundary against malicious notebooks; same-origin
  browser data is accessible to trusted Python code. Production worker CSP
  blocks cross-origin fetches and additional worker creation.
- KeraData, KeraTrain, KeraBench and KeraHub: uploaded registry, stage counts,
  proposed training configs, actual uploaded tokenizer measurements, example
  prediction coverage, and actual runtime availability information.
- IndexedDB migration preserves chats, documents, preferences; full workspace
  export/delete includes notebook data and practice. Existing consent gates
  retain user control over model downloads and cloud calls.

## Source integration

The two HTML references, ecosystem TSX and UI specification informed the
teal/sand module navigation, learning, creator, voice and training screens.
The existing secure runtime was retained rather than importing external
scripts, prototype records APIs, and illustrative progress from the designs.
`training/v3/source-receipts.json` records SHA-256 and byte sizes for all 14
inputs. Both uploaded training archives contributed runnable scripts, authored
benchmark questions, toolkits, configs and evidence. Raw Wikipedia content,
Parquet, and corpus-derived tokenizer vocabularies are not committed; original
uploads remain under user control. The corpus and tokenizer results in the
dashboard are labeled as uploaded evidence; the fixture score is not a model
quality score. Proposed GPU scripts and infrastructure are not provisioned.

## Known boundaries

- KeraLab is an actual local notebook workspace, not a full hosted Kaggle
  replacement. No public dataset publishing, competitions, remote Jupyter,
  pip package downloads, managed GPUs or multi-user isolation are provisioned.
- Voice availability and accuracy depend on installed voices and browser ASR.
  IndicConformer, Maya and Pipecat have not been connected or live-verified.
- Model host access, hardware, gateway credentials and infrastructure are still
  required to verify all live inference providers and produce a trained model.
  No claim of native-reviewed Malayalam model quality is made.
- The download consent gate remains. This avoids starting a large model
  download on first visit without consent; there is no silent cloud fallback.
- Corpus PII redaction is heuristic, not an anonymization guarantee. A legal
  review of the acquisition, dataset redistribution and training permissions
  is required before publication. Benchmark questions need native review.

## Execution evidence (19 December 2026)

The uploaded 322-record Wikipedia JSONL was processed locally with the
corrected Unicode mark handling and native BLAKE2 MinHash plus exact Jaccard
confirmation. Output: 321 documents, 1,863,266 characters, 15 long-digit
redactions across 10 documents and no quality flags. This is a rerun of the
supplied corpus, not a new internet crawl. The Parquet itself is not committed.
`training/v3/verification/corpus-rerun-manifest.json` and
`artifact-checks.json` record real run metadata and hashes.

All three uploaded tokenizer files were independently loaded and evaluated.
Measured isolated Malayalam tokens/word: English-oriented baseline 26.196,
16k BPE 2.247, 32k BPE 1.928. The baseline is not Qwen or Llama; the test is
seed-scale and not model-generation quality. A separate BPE smoke test trained,
serialized, loaded and round-tripped real Malayalam text.

The source-like legacy sample raw/Manglish files are omitted from the public PR.
Pattern-validation source values are replaced by artificial runtime-constructed
values, and the legacy self-test uses the integrated offline suite. This keeps
the public source free of the uploaded contact-like fixture records.

## Updated training archive

The uploaded KeraLLM-training (2).zip supplements PR #3 with 35 additional
benchmark items, tokenizer fragmentation measurements on supplied artifacts,
and the BLEU/chrF/F1 supplementary report. See
[training tracker](../training/v3/docs/TRACKER_3.0.md) and
[tokenizer decision](../training/v3/docs/TOKENIZER_DECISION.md). The public
repo excludes raw corpus and vocabulary files, including external vocabulary
artifacts, and does not publish source text fragments in aggregate reports.

## Moat roadmap and local contribution foundation

See [all 50 roadmap features](KERALLM-MOATS.md) and the machine-readable
[registry](roadmap/moats.json). KeraData stores manually entered, consented text
correction drafts from Learn/Create/Voice locally, with draft export and deletion.
No automatic collection, native approval, training permission, network upload,
royalty, or deletion of exported copies is claimed.

## Second product expansion audit

[50 uploaded product requirements](KERALLM-PRODUCT-UPGRADE.md) have explicit
remaining release gates. KeraTools provides deterministic local utilities,
document drafts, diagnostics, shaping inspection and speech controls. This
does not certify output correctness, legal/clinical advice, device latency,
actual model downloads or government integrations.

## Wave 2 expansion

[Wave 2 audit](KERALLM-WAVE2.md) preserves all fifty numbered requirements and
their external acceptance gates. KeraWave implements local-only donation
drafts, notebook round-trip, explicit output caps, recovery of local chat
turns, dated source warnings, word analysis, a bounded digest check, elder
controls, and sourced offline emergency contacts. No live external service,
verified model quality, official filing, new audio collection or certification
is claimed.
