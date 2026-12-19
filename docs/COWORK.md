# KeraLLM Cowork workspace

All modules live in the existing responsive Studio PWA. No second client or inference server is needed.

| Module | Implemented behavior |
|---|---|
| Cowork / New chat | Opens the actual KeraChat runtime |
| Projects, Skills, Agents | IndexedDB CRUD and JSON export of project context, reusable prompts and agent instructions; stage in KeraChat for real inference |
| Scheduled tasks | One-shot local-only prompts using an imported GGUF or Transformers WASM, at most 128 output tokens independently of chat budgets. Automatic runs require an open tab, explicit opt-in and Web Locks. Interrupted runs can be recovered and retried, never marked successful on interruption. |
| Knowledge base / Document AI | PDF/text extraction, multilingual E5 local embedding, cosine retrieval with source page and score, delete and local chat handoff; scanned PDF OCR still requires a separate real OCR engine |
| Connectors / Custom APIs | Authenticated configuration listing and fixed operator-vetted HTTPS JSON calls; no arbitrary URLs in user inputs |
| Sarvam API | Real v2 chat completion, measured provider token usage (when present), Saaras v4 Malayalam transcription, Bulbul v3 Malayalam WAV synthesis |
| Voice Agents | Browser microphone capture or uploaded short audio, STT → LLM → TTS turn. Audio held in memory before explicit submission. Not telephony, continuous WebRTC or background voice agents. |
| Content Studio | Existing KeraCreate creative prompt workflows use the actual KeraChat engines |
| Code | Existing real CPython WebAssembly notebook execution in KeraLab |
| Token Factory | Real SmolLM2 tokenizer or user-imported Hugging Face tokenizer.json; token IDs, total count and tokens/word, export. Local tokenizer import is offline. Sarvam API reports provider usage separately. |

## Gateway

Set the deployment-only `SARVAM_API_KEY` and optionally `SARVAM_CHAT_MODEL` (default `sarvam-105b-conversations`). The browser retains only the KeraLLM gateway bearer token in memory; global cloud consent and a live connection are required. The upstream key is never returned. Media are uploaded only after a user clicks a cloud operation. Sarvam endpoints use the fixed `https://api.sarvam.ai` origin and documented `api-subscription-key` header. Actual live calls require a valid account, credits and network access. REST STT supports a maximum 30-second recording; the microphone capture is capped at 30 seconds, uploaded duration is enforced upstream.

Custom APIs require trusted operator configuration, for example:

```json
{"public-catalog":{"url":"https://your-real-domain.example/catalog","method":"GET"},"internal-workflow":{"url":"https://your-real-domain.example/submit","method":"POST","bearer_env":"WORKFLOW_API_TOKEN"}}
```

This is an illustrative configuration, not a configured integration. Set a real HTTPS endpoint and optional server-side bearer environment variable. The gateway rejects user-supplied destination URLs, HTTP, literal IPs, local suffixes, credentials embedded in URLs, nonstandard ports, redirects, unexpected request methods, oversized payloads and responses. Operator endpoints are shared by gateway users: grant least privilege, validate POST bodies upstream, ensure the host resolves to the intended public service, and enforce egress ACLs at deployment. No OAuth marketplace or unrestricted plugin execution is provided.

## Uploaded archive audit

The [file inventory](roadmap/cowork-upload-inventory.json) records all 417 regular members of the four latest archives and their containing archive SHA-256 digests. The 44-file wllama sample and 58-file KeraLLM 3.0 sample are alternate clients/server implementations; the existing authenticated gateway, real wllama, WASM, download consent and PWA are retained instead of replacing them with duplicate, unverified implementations. The four-file Malayallm Master contains UI and the prior moat registry; retain the audited unified Studio rather than importing standalone claims. The 311-file master archive includes synthetic corpora, instructions, bundled WASM, a tiny GGUF and training artifacts. The seven KeraCore config/vocab/weight member digests match the already pinned 50 MB archive manifest exactly. We do not duplicate weights, publish unreviewed synthetic data, or claim that archive presence proves training quality.

The uploaded `kerallm-bpe-32k.json` (SHA-256 `49a65ef9f7a2de8adae4e1283d011d5cff45c1e7bf8f15c04730c381d4f76b49`) was loaded with the real Transformers tokenizer; “മലയാളം കേരളം” produced IDs 4784 and 2102 (two tokens without special tokens). To use the same artifact offline, extract it from the supplied archive and import it in Token Factory. No model weight download is needed for this workflow.

Reference documentation: [Sarvam chat](https://docs.sarvam.ai/api/token-factory/chat-completions), [speech-to-text](https://docs.sarvam.ai/api/api-guides-tutorials/speech-to-text/rest-api), [text-to-speech language](https://docs.sarvam.ai/api/api-guides-tutorials/text-to-speech/how-to/set-the-language).

## Verification

`tests/test_cowork.py` tests authenticated fail-closed behavior with the actual FastAPI routes, operator configuration, input validation and lack of credentials. Browser tests exercise real IndexedDB, offline reload, XSS-safe rendering, local tokenizer computation and (when `KERALLM_GGUF_PATH` is set) real offline scheduled inference. They intentionally do not fake external Sarvam, remote connectors or weights.
