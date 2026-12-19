# KeraLLM · മലയാളത്തിന്റെ AI

Malayalam-first AI workspace. A Next.js 15 web application, Python gateway,
GPU inference services, a real MCP STDIO server, and model training/evaluation tools.

**Status: initial implementation / pre-release.** No KeraLLM weights are bundled,
no model is claimed trained, and no generated responses are fabricated. An
operator must configure and test inference checkpoints and credentials. A healthy
gateway means only that the gateway and its database are reachable.

## Quick start — existing inference provider

Requires Python 3.12, Node 22/24 and pnpm 11.25.0.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e '.[dev]'
pnpm install --frozen-lockfile
cp .env.example .env
python -c 'import secrets; print(secrets.token_urlsafe(32))'
```

Set `KERALLM_USERS='{"admin":"<generated-random-token>"}'` in your private
`.env` along with the actual vLLM endpoint, served model name and provider key.
A vLLM server needs the correct tool parser and automatic tool choice if media
tools are enabled (see [vLLM documentation](https://docs.vllm.ai/en/latest/features/tool_calling/)).

In two terminals (from the repository root):

```bash
set -a; source .env; set +a
uvicorn agents.api:app --port 8080
```

```bash
set -a; source .env; set +a
pnpm dev
```

Open **http://localhost:3000**, paste your access token and connect.
SQLite is the default development database; use PostgreSQL in deployment.

## Local Docker deployment

Configure `.env` including a URL-safe POSTGRES_PASSWORD, access tokens, and
real provider endpoints. Then:

```bash
docker compose up --build
```

Optional GPU profiles: `text`, `image`, `voice`, `video`. For internal
providers set VLLM_BASE_URL=http://vllm:8000/v1, FLUX_BASE_URL=http://flux:8100/v1,
STT_BASE_URL=http://stt:8400/v1, TTS_BASE_URL=http://tts:8500/v1, and the actual
model IDs/keys. Enable **only** the profiles your GPU capacity supports.

```bash
docker compose --profile text --profile image up --build
```

No paid infrastructure is provisioned by these commands until you run them.
See [deployment](docs/DEPLOYMENT.md) and [model card](docs/MODEL_CARD.md).

## What is implemented

- Streaming OpenAI-compatible text and bounded tool calls; Malayalam/English prompt.
- Owner-scoped sessions, messages, feedback, media, database quotas and deletion.
- Real PNG/WAV generation adapters, RQ/Redis queue for actual video generation.
- Turn-based browser recording → ASR → LLM → TTS, with an audio-file alternative.
- Next.js chat, voice and settings routes; authenticated media playback/download.
- Actual Python FastMCP STDIO server and tool forwarding to the gateway.
- Diffusers FLUX.2 Klein/HunyuanVideo 1.5 and Transformers ASR/TTS service code.
- Corpus cleaning/mixing, byte-level tokenizer training, causal-LM training,
  supervised fine-tuning, DPO, safetensors export check and live evaluations.
- CI matrix, Docker Compose, Kubernetes gateway/web manifests and opt-in releases.

## Tests

```bash
make lint
make typecheck
make test
make build
```

SQLite tests use actual disk files. The MCP test starts a real HTTP gateway
and stdio process. GitHub CI additionally uses real PostgreSQL and Redis;
it does not download GPU weights or pretend to test generation.
Run `python scripts/live_smoke.py --all --audio /path/to/malayalam.wav` against
an actual running deployment after exporting KERALLM_API_URL and KERALLM_TOKEN.
This is a strict live test and fails if an expected service is unavailable.

## Documentation

[Architecture](docs/ARCHITECTURE.md) · [API](docs/API.md) ·
[Deployment](docs/DEPLOYMENT.md) · [Training](docs/TRAINING.md) ·
[Voice](docs/VOICE_AGENT.md) · [Model card](docs/MODEL_CARD.md) ·
[Security & privacy](docs/SECURITY.md) · [Specification coverage](docs/SPEC_COVERAGE.md)

Code is Apache-2.0 under the repository LICENSE. External models and datasets
retain their own licenses. Review them before commercial deployment.
