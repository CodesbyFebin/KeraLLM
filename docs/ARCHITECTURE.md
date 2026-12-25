# Architecture

```mermaid
flowchart LR
  Browser -->|HTTPS bearer| Web[Next.js proxy]
  Web --> API[FastAPI gateway]
  MCP[MCP STDIO] --> API
  API --> DB[(SQLite / PostgreSQL)]
  API --> VLLM[vLLM OpenAI-compatible]
  API --> IMG[Diffusers image]
  API --> STT[ASR]
  API --> TTS[TTS]
  API --> RQ[(Redis RQ)]
  RQ --> GPU[Hunyuan worker]
  GPU --> Media[(Shared media volume)]
  API --> Media
  API --> Search[SearXNG]
```

Browser calls an allowlisted same-origin proxy. The proxy forwards the bearer
token; authorization and fixed-window quotas are enforced in the gateway.
The gateway never accepts arbitrary provider URLs from users or model tools.
Model tools are registered only when configured; arguments are validated.
A successful streamed exchange and its tool metadata are committed together.
An interrupted/failed stream is not committed. Side effects already performed
by tools are not rolled back. Media jobs are distinct owned records.

SQLite is intended for local use; PostgreSQL handles concurrent deployment.
`Store.init()` applies ordered migrations (`agents/migrations.py`) inside a
transaction and records them in `schema_migrations`; the baseline uses
`IF NOT EXISTS`, so existing databases are adopted without data loss. Queries
use canonical `?` placeholders and `agents/sql.py` rewrites them for PostgreSQL
without touching string literals, identifiers, comments or dollar-quoted text.
SQLite connections enable WAL mode. Media state is persisted
separately from Redis. A worker generates MP4 frames, writes atomically, and
sets completed only after an output exists. Killed workers can leave a job
running: a production reconciliation/retention service is still required.

The gateway emits one JSON log line per request with an `X-Request-ID`,
records Prometheus counters/histograms at `/metrics`, and exposes `/ready`
(DB plus configured providers). OpenTelemetry tracing is optional and enabled
by `OTEL_EXPORTER_OTLP_ENDPOINT` with the `observability` extra. Bearer
authentication accepts static tokens (with rotation) or OIDC/JWT access tokens.

The gateway and the worker share an absolute media mount. Object storage,
OIDC/NextAuth, advanced distributed rate limiting, VAD/full duplex realtime
voice, multi-GPU orchestration and high availability are subsequent work.

## KeraLab workspace

The uploaded teal/sand workspace design is adapted as the Next.js `/lab` route.
The upload's external records action API and simulated Python evaluator are not
deployed. The existing gateway owns authenticated datasets/notebooks/competitions
in SQLite or PostgreSQL. Notebook writes use a version precondition; dataset
deletion detaches notebooks and advances their versions. Browser notebooks load
private data on explicit action and execute actual Python through a dedicated
local Pyodide worker with a time limit and stop control. The worker is **not** a
sandbox for untrusted code; no code is executed on the gateway. Server scoring
uses a hidden string-label snapshot and a unique account/competition constraint,
not browser-supplied scores or generated leaderboard rows. Public inputs are
intentionally shared among authenticated accounts. Isolated multi-tenant compute,
object storage, invitations and hosted compute quotas require further work.
