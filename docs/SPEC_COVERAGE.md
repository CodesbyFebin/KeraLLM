# Master specification implementation coverage

The uploaded blueprint is the architectural target, not a verified dependency
manifest. This first PR intentionally implements real code paths rather than
creating empty files or marking missing integrations as successful.

| Area | Implemented | Outstanding or changed |
|---|---|---|
| Web | Next.js 16 chat, settings, voice, proxy, sessions, feedback, media, stop | Direct OpenAI NDJSON instead of AI SDK v7; no NextAuth/Drizzle, PWA offline or separate Node API |
| Data | SQLite and PostgreSQL, scoped records, atomic exchange, quotas | Managed tenancy, object store/S3, retention, full migrations |
| Text | vLLM-compatible APIs, streaming, bounded tools | Train/release 7B or 105B weights; actual model-specific tool parser/live validation |
| Image | Real FLUX.2 Klein Diffusers text-to-image and adapter | FLUX.3/up-sampler/reference-editing not verified |
| Video | Redis/RQ and HunyuanVideo15 pipeline, status/poll/download | Worker failure reconciliation and real hardware validation |
| Speech | Whisper-compatible ASR / Transformers TTS, browser turn recording | Pipecat realtime/full duplex, IndicConformer fine-tune, Maya voices and streaming PCM |
| MCP | Real STDIO FastMCP APIs | Additional connector auth, code interpreter intentionally omitted pending sandbox |
| Training | Data, tokenizer, causal LM, SFT/DPO, export and exact-match evaluation | Full benchmark suites, dataset acquisition/license review, distributed 7B/105B training |
| Infra | Compose profiles, manual image publish and K8s web/gateway + worker manifest, CI | Terraform cloud resources, complete GPU K8s services, Prometheus/Grafana, automated provider deployments |
| Governance | Security/privacy notes and license boundary | Formal DPDP/legal documents and compliance review |

No GPU or cloud provider is provisioned, no model weights are included, and
model-dependent paths require live tests. CI checks code and actual local
services; the optional live smoke/eval paths are separate. Do not represent
this branch as a fully production-validated release.

See [Master integration](MASTER-INTEGRATION.md) for the updated v3 workspace and
requirements reconciliation, including the real KeraLab hosted records and local
Python execution. The historical table above describes the first PR baseline.
