# KeraLLM Ultimate 4.0 RC7 — production hardening record

Date: 26 Dec 2026 · Branch `feat/kerallm-ultimate-4.0` (PR #29)

## 1. Model capability registry (`agents/models.py`)

`capabilities(model_name)` matches a substring of the served model name and
returns `context`, `max_output`, `tool_parser` and `thinking`:

| Model family | Context | Max output | Tool parser |
|---|---:|---:|---|
| Qwen3 | 32768 | 1024 | hermes |
| Qwen2.5 / Qwen2 | 32768 | 1024 | hermes |
| SmolLM2 | 8192 | 512 | hermes |
| Gemma | 8192 | 1024 | hermes |
| Llama-3 | 8192 | 1024 | llama3_json |
| Mistral | 32768 | 1024 | mistral |
| Sarvam | 8192 | 1024 | hermes |
| unknown | 8192 | 1024 | hermes |

`/chat` uses the registry entry for its context budget and output cap.

## 2. Tokenizer-aware budgeting (`agents/context.py`)

- Exact counting with a Hugging Face tokenizer when `KERALLM_TOKENIZER` names a
  model id or local path; otherwise a conservative character estimate
  (`CHARS_PER_TOKEN`, default 3) — `count_tokens` is used everywhere.
- Counted costs: per-message overhead (4), tool schemas (`tools_tokens`),
  `tool_calls` payloads, reply priming (3), the output reservation.
- `trim_conversation` keeps the system message plus the newest messages that
  fit; it never leaves a `tool` result without its assistant message.
- **Per-round recalculation**: `providers.stream_chat` calls `trim_conversation`
  before *every* request (up to 5 tool rounds), so tool results and schemas
  cannot push the request past the model window.

## 3. Video worker recovery (`inference/video/`)

- **Heartbeat**: `generate()` starts a thread that calls `store.touch_media`
  every `VIDEO_HEARTBEAT_SECONDS` (30) while the model runs.
- **Lease fencing**: completion uses `store.complete_media`, an
  `UPDATE … WHERE state='running'` — a job that was expired or reassigned fails
  with "lease lost" instead of overwriting state.
- **Stale expiry**: `expire_stale` fails `queued`/`running` video jobs whose
  `COALESCE(heartbeat, created)` is older than `VIDEO_STALE_SECONDS` (7200).
- **Periodic recovery**: `run_worker.py` runs a background thread calling
  `expire_stale` every `VIDEO_RECOVERY_SECONDS` (300), and once at startup; the
  `SimpleWorker` keeps the pipeline cached between jobs.
- Migration 3 adds `media.heartbeat` (SQLite and PostgreSQL).

## 4. Test evidence (run in this sandbox)

| Check | Result |
|---|---|
| Python suite, SQLite | **74 tests OK** (1 skipped: Redis-backed) |
| Python suite, PostgreSQL (pgserver, fresh cluster) | **78 tests OK** (2 skipped) |
| `providers.py` coverage | **91%** (target 85%) |
| `context.py` / `models.py` coverage | 88% / 100% |
| Overall Python coverage | 66% |
| Ruff | clean |
| Web unit tests / typecheck | 61 pass, 0 fail / clean |

New tests: model registry, token counting (overhead, tools, tool calls, fake
tokenizer), trim never orphaning tool results, budget reservation, heartbeat
keep-alive, lease fencing, recovery loop, media/transcription/search/storage
provider paths, migration 3.

## 5. Still open

- Browser KeraTranslate and browser KeraRAG integration; KeraKnowledge corpus;
  full multilingual KeraGuard; larger-model evaluation; Malayalam benchmark
  still at 47% routed / 56.5% & 60% composite estimates vs the 85% target.
- GitHub repository description still needs the owner to edit it (API 403).
