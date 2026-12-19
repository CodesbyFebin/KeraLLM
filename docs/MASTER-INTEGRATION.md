# KeraLLM master specification and KeraLab integration

The [uploaded master target](MASTER-SPEC-TARGET.md) is preserved with its planned
labels, normalized navigation links and SHA-256. It is not a replacement for
current operating documentation. The [input inventory](roadmap/keralab-inputs.json)
records the exact uploaded archive and standalone UI variants. The newest Malayalam Workspace and Archive.zip variants, the standalone HTML and React files all inform the teal/sand layout
and workflows; the archive references an absent records service and includes a
JavaScript-based Python simulator and a canned assistant reply function. The additional [50 moat proposals](roadmap/moat-proposals.json) are preserved verbatim and associated with IDs 1–50. Seed leaderboard rows, fake compute metrics,
model cards without evidence, simulated executions, generated forum identities
and external service assumptions were not deployed. No data from those examples
is inserted into the persistent workspace.

## Distinct requirements and evidence

The [100-feature JSON registry](roadmap/feature-registry.json) retains each original
title, description, dependencies, author status, impact and source metadata,
plus an independent implementation audit and release gate. It is accessible from
KeraLab without authentication. The source size summary covers only 50 items.
Its 51–100 are different from the [Wave 2 PDF](roadmap/wave2.json); the earlier
[product specification](roadmap/product-upgrade.json) also has its own numbering.
These are separate requirement sets, not duplicate IDs or interchangeable features.
The existing [moat audit](KERALLM-MOATS.md) and [Wave 2 audit](KERALLM-WAVE2.md)
remain authoritative for those sources. No full-feature completion is claimed.

| Master section | Real current implementation | Remaining acceptance gate |
|---|---|---|
| Core model | Existing vLLM-compatible streaming, browser-native providers, tokenizer evaluation artifacts | Trained/released 7B checkpoint, actual hardware inference and model-specific parser tests |
| Image/video/speech | Existing authenticated provider paths, RQ media job architecture and browser speech controls | Weights, GPU allocation, end-to-end generation, editing, streaming IndicConformer/Malaya TTS |
| Dedicated voice | Existing recorded-turn STT → LLM → TTS API, explicit local speech | Pipecat/Silero live full-duplex pipeline, real barge-in, backchannel eval and P50 measurement |
| Tools/MCP | Bounded function loop and real STDIO MCP | Live tool endpoints, Streamable HTTP and isolated remote code interpreter |
| Frontend | Next.js, local PWA, four browser provider adapters, Malayalam-first studio; new KeraLab route | Full bilingual parity, native voice/device verification, OAuth/AI SDK/shadcn stack choices not assumed |
| Database | Actual SQLite/PostgreSQL owner-scoped data, transactional quota, revision checks and competition constraints | Managed tenancy, object storage, backup/restore, retention and formal migration strategy |
| KeraLab | Authenticated private dataset CRUD, provenance/hash, real notebook CRUD and Python/WASM, explicit publication and exact-match scoring | Closed-data compute that never downloads data, distributed notebooks, community moderation, billing, model registry and forum |
| Training | Corpus, tokenizer, benchmark harness, authored benchmark data, configuration and limited offline evidence | Licensed full dataset, reviewed consent, real CPT/SFT/DPO runs and weights releases |
| API contract | Existing NDJSON (not SSE) chat, media references (not direct binary response), /voice recorded upload | API version negotiation and streaming PCM; master sample curl payloads not current contract |
| Deployment | Docker Compose profiles, CI and existing K8s manifests | Allocated GPUs, provisioned external services, TLS/WAF, object-storage and load testing |
| Observability | Local usage/error metadata, health endpoint scoped to DB | Prometheus/Grafana/OTel, real service readiness, retention and alerts |
| DPDP/legal | Existing privacy gates, consent drafts, personal record deletion and security notes | Counsel-reviewed compliance, consent system, data retention and erasure across backups, registration/rights |
| GPU/cost | Capability probe and CPU fallback | Hardware and tariff allocation not assumed; benchmark actual memory/latency |
| Benchmarks | Existing real tokenizer/data checks and fixture evaluation harness | No claim of 70% accuracy, >85% tools, >95% appropriate refusal or <800 ms audio without reproducible results |
| Roadmap/licensing | Source requirements audited; actual repository license situation must be checked separately | Funding, model/data permissions, governance and production launch evidence |

## Run and verify

Install the repository dependencies, configure `KERALLM_USERS` and
`KERALLM_API_URL` following the existing README, then open `/lab`. The token is
kept in component memory only and must be re-entered after reload. Explicitly
saving notebook content sends it to the server. Code is executed only in the
local Python worker; private data is loaded into the browser on explicit action.
Trusted-code warning is mandatory; network-isolated execution is not provided.
The original offline Studio remains available at `/studio/index.html#lab`.
The exact-match scorer is deliberately simple; it does not establish participant
identity, rule out external collaboration, or validate machine-generated answers.

Tests: `pnpm test`, `pnpm typecheck`, `pnpm build`,
`python -m unittest discover -s tests -v`, and
`pnpm --filter @kerallm/web test:lab` (requires production build and Chromium,
installs no model weights). The lab browser suite launches a real temporary
SQLite-backed gateway and Next.js server. PostgreSQL runs through the existing
CI database integration. No mocked API routes or simulated Python are used.
