> **Uploaded target specification, not current operating instructions.** The original architecture, commands, API shapes and contact/branding targets are retained as requirements; they may not match the current branch. Use [README](../README.md), [API](API.md), and [master integration audit](MASTER-INTEGRATION.md) for verified behavior. Source SHA-256: `bcf09ce6852be8104539dbadd45e4d4cf2c84f684f5aa83e48b2e6eb62f4e177`.

# KeraLLM

**കേരളത്തിന്റെ ഭാഷാ മോഡൽ — Kerala's Language Model**

A **Malayalam-first** large language model project with a dedicated **multimodal voice agent**: a 7B-class model, custom Malayalam BPE tokenizer, streaming inference via vLLM, image generation, video generation, Malayalam text-to-speech, and a Pipecat voice pipeline with barge-in and Malayalam speech-to-text.

Built in **Kerala, India**.

> ***Status: pre-release / in development.** Architecture, integrations, benchmarks, and deployment details below describe the target system and work in progress. Anything marked **Target** or **Planned** is not yet a shipped or independently verified result. Model names, versions, and licences must be re-verified against upstream releases before a public release.*

---

## Table of Contents

- [**Features**](#features)
- [**Architecture**](#architecture)
- [**Tech Stack**](#tech-stack)
- [**Quick Start**](#quick-start)
- [**Repository Structure**](#repository-structure)
- [**Configuration**](#configuration)
- [**Inference Services**](#inference-services)
- [**Voice Agent**](#voice-agent)
- [**Training Pipeline**](#training-pipeline)
- [**API Reference**](#api-reference)
- [**Frontend**](#frontend)
- [**Deployment**](#deployment)
- [**Monitoring and Observability**](#monitoring-and-observability)
- [**Data and Privacy (DPDP)**](#data-and-privacy-dpdp)
- [**GPU Requirements**](#gpu-requirements)
- [**Benchmark Targets**](#benchmark-targets)
- [**Roadmap**](#roadmap)
- [**Contributing**](#contributing)
- [**Legal and Compliance Checklist**](#legal-and-compliance-checklist)
- [**Licence**](#licence)

---

## Features

### Core Language Model

- **7B-class transformer** adapted for Malayalam
- **Custom BPE tokenizer** with expanded Malayalam coverage for conjuncts, pre-base vowels, and agglutinative morphology
- **Manglish-native**: Malayalam–English code-switching treated as a first-class input style
- **Streaming inference** via vLLM with PagedAttention, continuous batching, chunked prefill, and prefix caching
- **OpenAI-compatible API** for drop-in client compatibility

### Multimodal Generation (Planned Integrations)

| **Modality** | **Planned component**        | **Capability**                                |
| ------------ | ---------------------------- | --------------------------------------------- |
| Image        | FLUX-family image model      | Text-to-image and image editing               |
| Video        | HunyuanVideo-family model    | Text-to-video and image-to-video, short clips |
| Speech (TTS) | Malayalam-capable neural TTS | Streaming speech output                       |
| Speech (STT) | IndicConformer-family model  | Streaming Malayalam-first transcription       |

> *Pin exact model checkpoints, parameter counts, context lengths, and licences in `docs/MODEL_CARD.md` once each integration is tested. Do not publish upstream marketing figures as KeraLLM results.*

### Dedicated Voice Agent

- **Pipecat pipeline**: VAD → STT → LLM → TTS with overlapped streaming
- **Barge-in** with Malayalam backchannel suppression (അതെ, ഹാ, അതാ, etc.)
- **Streaming TTS** beginning at sentence boundaries
- **Target time to first audio:** 500–800 ms P50 on same-region infrastructure
- **Tool calling in voice mode**, e.g. “ഒരു ചിത്രം സൃഷ്ടിക്കൂ” triggers image generation

### Agent and Tool Calling

- Function calling with a bounded multi-step loop
- Planned tools: `generate_image`, `generate_video`, `generate_speech`, `web_search`, `code_interpreter`
- **MCP server** exposing KeraLLM tools to MCP-compatible clients
- **3-layer feedback** (👍/👎 → category → free text) for preference-data collection

### Frontend

- Next.js App Router, Tailwind CSS, shadcn/ui
- Mobile-first PWA
- Bilingual Malayalam + English UI; Manglish input accepted
- Noto Sans Malayalam + Anek Malayalam font stack
- Dark mode, session search, export, mic input, streaming cursor, jump-to-latest

---

## Architecture

```
┌──────────────────────────────────────────────────────────────────────────────┐
│ CLIENT (PWA / Mobile / Desktop)                                              │
│ Next.js · AI SDK · Tailwind · shadcn/ui · WebRTC/WebSocket (voice)           │
└──────────────────────────────────┬───────────────────────────────────────────┘
                                   │ SSE (text) / WebSocket (voice)
┌──────────────────────────────────▼───────────────────────────────────────────┐
│ EDGE / CDN                                                                   │
│ TLS · WAF · rate limiting · bot protection                                   │
└──────────────────────────────────┬───────────────────────────────────────────┘
                                   │
┌──────────────────────────────────▼───────────────────────────────────────────┐
│ API LAYER                                                                    │
│ /api/chat · /api/image · /api/video · /api/speech · /api/sessions · /ws/voice│
│ Auth → rate limiter → validation                                             │
└──┬──────────────┬──────────────┬──────────────┬──────────────┬───────────────┘
   │              │              │              │              │
┌──▼──────┐  ┌────▼─────┐  ┌────▼─────┐  ┌─────▼────┐  ┌─────▼──────────┐
│  vLLM   │  │  Image   │  │  Video   │  │   TTS    │  │      STT       │
│  :8000  │  │  :8100   │  │  :8300   │  │  :8500   │  │     :8400      │
└─────────┘  └──────────┘  └──────────┘  └──────────┘  └────────────────┘
   │              │              │              │              │
┌──▼──────────────▼──────────────▼──────────────▼──────────────▼───────────────┐
│ DATA + STATE                                                                 │
│ PostgreSQL · Redis (queue/cache/pub-sub) · S3-compatible object storage      │
└──────────────────────────────────────────────────────────────────────────────┘

```

Full design notes: [**`docs/ARCHITECTURE.md`**](./ARCHITECTURE.md)

### Voice Pipeline

```
Browser (WebRTC / WebSocket)
  → Silero VAD
  → Streaming Malayalam STT
  → KeraLLM via vLLM (streaming, tool calling)
  → Sentence-boundary detection
  → Streaming TTS
  → Audio output
  allow_interruptions = true (barge-in)
  Malayalam backchannel suppression

```

---

## Tech Stack

| **Layer**               | **Technology**                                                          |
| ----------------------- | ----------------------------------------------------------------------- |
| Frontend                | Next.js (App Router), Tailwind CSS, shadcn/ui                           |
| AI streaming            | Vercel AI SDK                                                           |
| State / i18n            | Zustand, next-intl                                                      |
| ORM / Auth              | Drizzle ORM, Auth.js                                                    |
| Text inference          | vLLM                                                                    |
| Image / video inference | Diffusers-based services (checkpoint TBD)                               |
| TTS / STT               | Malayalam-capable neural TTS; IndicConformer-family STT                 |
| Voice framework         | Pipecat + Silero VAD                                                    |
| Database / cache        | PostgreSQL 16, Redis 7                                                  |
| Object storage          | MinIO (self-hosted) or S3                                               |
| Containers              | Docker + Docker Compose; Kubernetes for production                      |
| Monitoring              | Prometheus, Grafana, OpenTelemetry                                      |
| GPU                     | IndiaAI Mission or equivalent A100/H100 capacity, subject to allocation |

Pin exact versions in lockfiles and service Dockerfiles; this table intentionally avoids unverified version claims.

---

## Quick Start

### Prerequisites

- Docker with NVIDIA Container Toolkit (for GPU services)
- GPU: RTX 4090 24 GB minimum for development experiments; A100 80 GB recommended for production text inference
- 32 GB+ RAM, 100 GB+ free disk for model downloads
- Node.js 22+, pnpm 9+
- Python 3.12+ for inference services

### Clone and Run

```
git clone https://github.com/CodesbyFebin/KeraLLM.git
cd KeraLLM
pnpm install
cp .env.example .env.local
# Edit .env.local. Never commit real secrets.
docker compose up -d
pnpm dev

```

Open [**http://localhost:3000**](http://localhost:3000/).

### Verify Services

```
curl http://localhost:8000/v1/models

curl -X POST http://localhost:8100/v1/images/generations \
  -H "Content-Type: application/json" \
  -d '{"prompt":"A houseboat on Alleppey backwaters at sunset"}'

curl -X POST http://localhost:8500/v1/audio/speech \
  -H "Content-Type: application/json" \
  -d '{"text":"നമസ്കാരം, ഞാൻ KeraLLM","voice":"default"}'

curl -X POST http://localhost:8400/v1/audio/transcriptions \
  -F "file=@test_malayalam.wav"

```

### Frontend Only (No Local GPU)

```
pnpm install
cp .env.example .env.local
# Point VLLM_BASE_URL at a reachable remote endpoint.
pnpm dev

```

### Inference Only

```
docker compose up -d vllm flux tts stt

```

### Voice Agent Only

```
docker compose up -d vllm tts stt voice-agent
# WebSocket: ws://localhost:8600/ws/voice

```

---

## Repository Structure

```
KeraLLM/
├── apps/
│   ├── web/               # Next.js frontend + API route handlers
│   └── api/               # Optional extracted API
├── agents/
│   ├── voice/             # Pipecat voice agent (Python)
│   ├── tools/             # Tool definitions
│   ├── prompts/           # System prompts
│   └── mcp/               # MCP server
├── inference/
│   ├── text/              # vLLM configuration
│   ├── image/             # Image generation service
│   ├── video/             # Async video worker
│   ├── tts/               # Text-to-speech service
│   ├── stt/               # Speech-to-text service
│   └── k8s/               # Kubernetes manifests
├── training/
│   ├── data/              # Dataset download, cleaning, mixing
│   ├── models/            # Tokenizer and training code
│   ├── eval/              # Evaluation suites and reports
│   └── scripts/           # Training-stage scripts
├── infra/
│   ├── terraform/
│   ├── k8s/
│   └── monitoring/
├── docs/
├── .github/workflows/
├── docker-compose.yml
├── Makefile
├── pnpm-workspace.yaml
└── package.json

```

---

## Configuration

See [**`.env.example`**](../.env.example). Key variables:

| **Variable**                            | **Default**                | **Description**                         |
| --------------------------------------- | -------------------------- | --------------------------------------- |
| `VLLM_BASE_URL`                         | `http://localhost:8000/v1` | vLLM endpoint                           |
| `VLLM_MODEL_NAME`                       | `kerallm-7b`               | Served model name                       |
| `FLUX_BASE_URL`                         | `http://localhost:8100/v1` | Image endpoint                          |
| `VIDEO_BASE_URL`                        | `http://localhost:8300`    | Video worker endpoint                   |
| `STT_BASE_URL`                          | `http://localhost:8400`    | STT endpoint                            |
| `TTS_BASE_URL`                          | `http://localhost:8500/v1` | TTS endpoint                            |
| `DATABASE_URL`                          | —                          | PostgreSQL connection string            |
| `REDIS_URL`                             | `redis://localhost:6379`   | Redis connection                        |
| `AUTH_SECRET`                           | —                          | Generate with `openssl rand -base64 32` |
| `AUTH_GOOGLE_ID` / `AUTH_GOOGLE_SECRET` | —                          | Google OAuth credentials                |
| `RATE_LIMIT_FREE` / `RATE_LIMIT_PRO`    | `60` / `200`               | Requests per minute                     |
| `S3_ENDPOINT` / `S3_BUCKET`             | — / `kerallm-media`        | Object storage                          |

---

## Inference Services

### Text (vLLM)

```
# inference/text/config/vllm-7b.yaml
model: kerallm/kerallm-7b
served_model_name: kerallm-7b
max_model_len: 8192
gpu_memory_utilization: 0.90
enable_chunked_prefill: true
max_num_batched_tokens: 8192
dtype: auto
tensor_parallel_size: 1

```

Enabled: PagedAttention, continuous batching, chunked prefill, automatic prefix caching.

### Image, Video, TTS, STT

Each service is independently deployable behind an OpenAI-style or job-based HTTP API. Before release, record for each one in `docs/MODEL_CARD.md`: exact checkpoint and revision, parameter count, precision/quantisation, measured VRAM, licence and commercial-use terms, and a reproducible smoke test. Video generation is asynchronous: jobs enter a Redis queue and clients poll for completion.

---

## Voice Agent

```
Microphone (16 kHz PCM)
  → Silero VAD
  → Streaming STT (partial + final transcripts)
  → KeraLLM via vLLM (streaming)
  → Sentence-boundary detection
  → Streaming TTS
  → Speaker output

```

### Barge-In Policy

| **Event**                       | **Detection**                                   | **Action**                                  |
| ------------------------------- | ----------------------------------------------- | ------------------------------------------- |
| User speaks during agent output | VAD + speech >300 ms + STT content              | Stop TTS, cancel LLM stream, start new turn |
| Backchannel (അതെ, ഹാ, അതാ)      | VAD + speech <300 ms, no substantive transcript | Ignore                                      |
| New sentence                    | VAD + speech >300 ms + STT partial              | Interrupt and process                       |

### Latency Budget (Target, P50)

| **Stage**                               | **Target**       |
| --------------------------------------- | ---------------- |
| VAD                                     | 50 ms            |
| STT finalisation                        | 100–200 ms       |
| LLM time to first token (prefix-cached) | 200–400 ms       |
| Sentence detection                      | 50–100 ms        |
| TTS first chunk                         | 100–200 ms       |
| Network (same region)                   | 30–80 ms         |
| **Total time to first audio**           | **\~500–800 ms** |

### Voice System Prompt

```
You are KeraLLM, a voice assistant from Kerala.
Respond in Malayalam unless the user switches to English.
Keep responses short (1–3 sentences) for natural voice flow.
If asked for an image or search, call the tool and describe
the result briefly in speech. Do not read URLs or code aloud.

```

---

## Training Pipeline

```
Continued pretraining → SFT (instruction tuning) → DPO (preference alignment)

```

Candidate data sources, each subject to licence and provenance review before use:

| **Dataset**                          | **Intended use**          |
| ------------------------------------ | ------------------------- |
| AI4Bharat Sangraha (Malayalam)       | Continued pretraining     |
| Malayalam FineWeb-Edu derivatives    | Continued pretraining     |
| Aya Malayalam                        | Instruction tuning        |
| Custom collected Malayalam SFT pairs | Domain instruction tuning |
| Feedback-derived preference pairs    | DPO                       |

Record exact dataset versions, licences, filters, deduplication, decontamination against eval sets, and token counts in the training run card. Tokenizer goals: substantially better Malayalam fertility (characters per token) than a general multilingual tokenizer, with conjuncts and agglutinative suffixes handled cleanly; publish the measured comparison, not an estimate, once evaluated.

---

## API Reference

Full reference: [**`docs/API.md`**](./API.md)

```
POST /api/chat          # SSE stream: text deltas, tool calls, finish
POST /api/image         # image/png
POST /api/video         # 202 { jobId, status: "queued" }
GET  /api/video/:id     # job status / result URL
POST /api/speech        # streaming audio
WS   /ws/voice          # PCM audio in/out + JSON transcript events
GET  /api/sessions
POST /api/sessions
GET  /api/sessions/:id
DELETE /api/sessions/:id
POST /api/feedback      # { messageId, rating, category, comment }

```

---

## Frontend

- **Malayalam-first typography**: 16 px minimum, generous line-height, no letter-spacing on Malayalam text
- **Mobile-first**: 375 px → 1440 px, installable PWA
- **Bilingual**: Malayalam + English UI strings, Manglish input
- **Colour**: deep teal/green + warm sand, not a generic purple/blue AI palette
- **Accessibility target (WCAG 2.1 AA)**: `aria-live` streaming region with debounced announcements, ≥24×24 px targets, full keyboard operation, ≥4.5:1 contrast

Key components: `ChatArea`, `MessageBubble`, `Composer`, `FeedbackBar`, `VoiceChat`, `AgentStatusBar`, `VideoMessage`, `Sidebar`.

---

## Deployment

### MVP (Single Node)

```
docker compose up -d
# Frontend :3000 · vLLM :8000 · image :8100 · video :8300 · STT :8400 · TTS :8500 · voice :8600

```

### Production (Kubernetes)

Build and push service images, apply manifests under `inference/k8s/` and `infra/k8s/`, and deploy the web app separately. Autoscale vLLM on waiting-request depth, the video worker on Redis queue length (scale to zero when idle), and voice/TTS/STT on concurrent connections. Validate every threshold with load tests before relying on it.

---

## Monitoring and Observability

- **vLLM**: waiting requests, time to first token, inter-token latency, GPU memory utilisation
- **API**: p50/p95/p99 latency, error rate, tokens/sec/user
- **Voice**: time to first audio, barge-in rate, sampled STT WER, TTS latency
- **Product**: DAU, sessions/user, 👍/👎 ratio
- **Alerts**: TTFT p95, GPU OOM / vLLM crash, error rate, video queue depth, voice TTFA p95
- **Tracing**: OpenTelemetry across browser → API → inference services

---

## Data and Privacy (DPDP)

Design goals under India's DPDP Act 2023; this section is an engineering checklist, not legal advice:

- Malayalam + English consent notices for user-facing data collection
- Documented lawful basis per dataset; research use segregated from commercial/product data
- Encryption in transit (TLS) and at rest, access controls, breach-notification runbook
- Retention schedule and erasure workflow for personal data
- India-region data residency where feasible
- Named accountable owner / DPO contact once incorporated

Maintain the detailed dossier in `docs/DPDP_COMPLIANCE.md` and have it reviewed by counsel before public launch or grant reporting.

---

## GPU Requirements

Planning estimates; measure and update per checkpoint and quantisation:

| **Profile** | **Hardware**      | **Notes**                                          |
| ----------- | ----------------- | -------------------------------------------------- |
| Development | 1× RTX 4090 24 GB | Quantised text model; time-sliced experiments      |
| Production  | 4× A100 80 GB     | Text, image+STT, video on demand, TTS              |
| Scale       | 8× H100           | Higher concurrency; dedicated fine-tuning capacity |

Cost depends on the actual compute allocation and tariff. Record the sanctioned rate and grant conditions in internal docs rather than asserting them publicly before allocation is confirmed.

---

## Benchmark Targets

No public benchmark claims until reproducible evals are run and reports are committed under `training/eval/reports/`.

| **Benchmark**                   | **Target**                                  |
| ------------------------------- | ------------------------------------------- |
| Malayalam MMLU-style accuracy   | >70%                                        |
| Manglish code-switching         | Competitive perplexity vs. strong baselines |
| Function-calling success        | >85%                                        |
| Appropriate-refusal rate        | >95%                                        |
| Voice time to first audio (P50) | <800 ms                                     |
| Malayalam token efficiency      | Measured chars/token vs. named baselines    |

Every published number must include dataset version, split, prompt format, decoding settings, date, and hardware.

---

## Roadmap

| **Phase** | **Deliverables**                                                              |
| --------- | ----------------------------------------------------------------------------- |
| v0.1      | 7B-class model + text chat + vLLM + basic UI                                  |
| v0.2      | Image generation + TTS + feedback system                                      |
| v0.3      | Voice agent + barge-in + Malayalam STT                                        |
| v0.4      | Video generation + MCP server + PWA + dark mode                               |
| v1.0      | DPDP review complete + production Kubernetes + load tested                    |
| Later     | Larger model, RAG with citations, voice cloning, API keys, on-device fallback |

Dates are set per milestone once compute allocation and eval results are confirmed.

---

## Contributing

See [**`CONTRIBUTING.md`**](../README.md#development). Short version: fork, branch as `feat/<name>` or `fix/<name>`, use conventional commits, open a PR to `dev` with tests and screenshots for UI changes.

```
pnpm test
pnpm lint
pnpm typecheck
cd training && pytest

```

---

## Legal and Compliance Checklist

Track status with evidence links in internal records; do not mark complete without documents:

- [ ] Incorporation and CIN
- [ ] DPIIT / Startup India recognition
- [ ] Kerala Startup Mission registration
- [ ] Trademark filing (“KeraLLM”, relevant classes)
- [ ] Founder IP assignment deeds
- [ ] DPDP compliance review
- [ ] GST registration (if applicable)
- [ ] IndiaAI Mission compute allocation and contract obligations
- [ ] Upstream model and dataset licence review

---

## Licence

Code is intended to be released under the **Apache License 2.0**; add the full `LICENSE` file before publishing. Model weights and training data carry their own upstream licences, listed per artifact in `docs/MODEL_CARD.md`. A repository-level licence statement does not override upstream terms.

## Acknowledgements

AI4Bharat, the Pipecat and vLLM communities, Black Forest Labs, Tencent, Sarvam AI, Kerala Startup Mission, and the IndiaAI Mission, for the open models, datasets, tooling, and ecosystem this project builds on.

## Contact

- Website: kerallm.in
- Email: [**team@kerallm.in**](mailto:team@kerallm.in)
- GitHub: github.com/CodesbyFebin/KeraLLM
- Hugging Face: huggingface.co/kerallm

**കേരളത്തിൽ നിർമ്മിതം · Built in Kerala**