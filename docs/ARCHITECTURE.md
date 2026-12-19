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
The first startup creates the schema idempotently. Media state is persisted
separately from Redis. A worker generates MP4 frames, writes atomically, and
sets completed only after an output exists. Killed workers can leave a job
running: a production reconciliation/retention service is still required.

The gateway and the worker share an absolute media mount. Object storage,
OIDC/NextAuth, advanced distributed rate limiting, VAD/full duplex realtime
voice, multi-GPU orchestration and high availability are subsequent work.
