<div align="center">

<img width="2736" height="912" alt="readme-banner-for-kerallm" src="https://github.com/user-attachments/assets/1ed87bbc-f881-4987-9cce-9dd676513971" />

### KeraLLM                  മലയാളത്തിന്റെ AI · Kerala's own AI workspace

Malayalam-first AI ecosystem. GGUF inference in the browser, local notebooks,
voice, model training and a data workspace. Built in Kerala. Self-hosted. Open source.
 <a href="https://github.com/CodesbyFebin/KeraLLM/actions/workflows/ci.yml">
   <img alt="CI" src="https://github.com/CodesbyFebin/KeraLLM/actions/workflows/ci.yml/badge.svg" /></a>
  <img alt="License" src="docs/badges/license.svg" />
  <img alt="Node" src="docs/badges/node.svg" />
  <img alt="Python" src="docs/badges/python.svg" />
  <img alt="Next.js" src="docs/badges/nextjs.svg" />
  <img alt="TypeScript" src="docs/badges/typescript.svg" />
  <img alt="pnpm" src="docs/badges/pnpm.svg" />
  <img alt="Docker" src="docs/badges/docker.svg" />
<br />
  <img alt="Inference" src="docs/badges/inference.svg" />
  <img alt="GGUF" src="docs/badges/gguf.svg" />
  <img alt="Offline" src="docs/badges/offline.svg" />
  <img alt="WebGPU" src="docs/badges/webgpu.svg" />
  <img alt="Isolation" src="docs/badges/isolation.svg" />
  <img alt="Inference location" src="docs/badges/inbrowser.svg" />
  <img alt="Runtime" src="docs/badges/wasm.svg" />
<br />
  <img alt="Malayalam" src="docs/badges/malayalam.svg" />
  <img alt="Script items" src="docs/badges/script.svg" />
  <img alt="Audio" src="docs/badges/audio.svg" />
  <img alt="Tokenizer" src="docs/badges/tokenizer.svg" />
  <img alt="Token efficiency" src="docs/badges/fertility.svg" />
  <img alt="Corpus" src="docs/badges/corpus.svg" />
  <img alt="DuckDB" src="docs/badges/duckdb.svg" />
  <img alt="Arrow" src="docs/badges/arrow.svg" />
<br />
  <img alt="JS tests" src="docs/badges/tests-js.svg" />
  <img alt="Python tests" src="docs/badges/tests-py.svg" />
  <img alt="Browser tests" src="docs/badges/tests-pw.svg" />
  <img alt="Audit" src="docs/badges/audit.svg" />
  <img alt="Status" src="docs/badges/status.svg" />
  <img alt="PRs" src="docs/badges/prs.svg" />

[Quick start](#quick-start--existing-inference-provider) ·
[Docker](#local-docker-deployment) ·
[What is implemented](#what-is-implemented) ·
[Tests](#tests) ·
[Browser studio](#kerallm-20--browser-studio) ·
[KeraLLM 3.0](#kerallm-30--local-ai-ecosystem-feature-branch) ·
[KeraLab](#kerallab-server-workspace-and-master-registry) ·
[Upstream audit](docs/UPSTREAM-AUDIT.md) ·
[KeraLearn](apps/web/public/learn/)

</div>
<img width="1024" height="576" alt="full-app" src="https://github.com/user-attachments/assets/8b8ae222-6cdb-4e52-ab88-2eb7d6b08dee" />

<sub>KeraLearn's 78-item script · real GGUF generation in the browser · the workspace — captured from a local run</sub>
<img width="2560" height="864" alt="image" src="https://github.com/user-attachments/assets/a693c376-8767-4ac3-a9b9-32a329b16c0e" />

<br />

<table>
<tr><td><b>Inference</b></td><td>GGUF through wllama (llama.cpp → WebAssembly), in the browser</td></tr>
<tr><td><b>Language</b></td><td>Malayalam-first: 78 script items with 78 recorded clips</td></tr>
<tr><td><b>Data</b></td><td>DuckDB WASM + Arrow in the browser; Polars + safetensors for corpus work</td></tr>
<tr><td><b>Offline</b></td><td>Banner, badges and audio ship with the repo — nothing to fetch at render time</td></tr>
<tr><td><b>Honest limits</b></td><td>No trained model bundled. Measured numbers are labelled with the model they came from.</td></tr>
</table>
---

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

## KeraLLM 2.0 — browser studio

The existing authenticated FastAPI workspace (including MCP/backend tools and media) remains at `/`. The new local-first studio is linked from it at `/studio/index.html`. It uses real SDKs and shows provider errors rather than generating synthetic answers.

- **Transformers.js:** CPU/WASM, onnx-community/SmolLM2-135M-Instruct-ONNX (q4). Small model intended for hardware compatibility; Malayalam answer quality is not guaranteed.
- **WebLLM:** WebGPU and models in the installed SDK catalog; default Qwen2.5 0.5B. The selected model ID is validated.
- **wllama:** choose a compatible GGUF file in settings; single-threaded WASM; chat template compatibility depends on the GGUF.
- **Chrome Prompt API:** browser-provided LanguageModel, if available; download and language support depend on Chrome and device.
- **Cloud:** explicit opt-in and in-memory bearer token; existing authenticated gateway/session/NDJSON chat. No silent cloud fallback or automatic replays. Cloud messages are stored by the service according to its configuration.
- **Local documents:** text/Markdown/PDF text extraction, multilingual E5 embeddings, cosine retrieval and page-level retrieved sources. No OCR; untrusted document text is passed as context, not executed. Retrieval labels are not guarantees of model citation accuracy.
- **Privacy:** IndexedDB chats/documents/preferences, export and delete. Credentials never intentionally saved; no upload of local document content. Model hosts receive asset requests on first use. Browser speech recognition requires separate confirmation because it may use a remote speech service. Browser site-data controls clear model caches. Stored transcripts are not encrypted; other users of the same browser profile may access them.

The production build vendors font files as inline data URLs, chunks engine code, hosts runtime WASM assets and generates a scoped service worker. Offline loading requires an initial successful online visit; offline inference additionally requires already downloaded compatible models/runtime assets. Service worker never caches gateway calls. HTTPS (or localhost) is needed for browser APIs.

```sh
pnpm install --frozen-lockfile
pnpm typecheck && pnpm test && pnpm build
pnpm --filter @kerallm/web exec playwright install chromium
pnpm --filter @kerallm/web test:browser
KERALLM_LIVE_BROWSER=1 pnpm --filter @kerallm/web test:browser
```

The live browser test requests a real CPU model and is opt-in because it downloads weights; no generated test doubles are used. GPU/native/GGUF generation requires the relevant hardware/browser/model. Existing deployment workflows and secrets are unchanged; a production deployment is not part of opening this review PR.

## KeraLLM 3.0 — local AI ecosystem (feature branch)
Open `/studio/index.html` and choose KeraLearn, KeraCreate, KeraVoice, KeraLab,
KeraData, KeraTrain, KeraBench or KeraHub. KeraLearn practice and notebook
source/results use IndexedDB (schema 3). KeraCreate prepares prompts for the
existing real chat runtime; KeraVoice uses consent-based browser speech
recognition and only an installed local Malayalam speech synthesis voice.
KeraLab runs actual Python/CPython in WebAssembly (Pyodide): import CSV/JSON/JSONL,
edit cells, run all, stop, persist and export. Run **only trusted personal code**:
Python can access browser APIs. This is not a shared multi-tenant execution sandbox.
The Python runtime is served locally and cached on initial use; subsequent runs
can work offline. Model downloads retain the existing explicit consent gate.

Training sources live under [training/v3](training/v3/README.md), along with
uploaded metadata and seed benchmarks. The dashboard shows uploaded evidence,
not production model performance; the example prediction scores are fixtures.
No trained model weights, raw corpus or derived vocabulary binaries are deployed.

- [50-feature moat roadmap and release gates](docs/KERALLM-MOATS.md)

- [Uploaded product expansion: 50 requirements and acceptance gates](docs/KERALLM-PRODUCT-UPGRADE.md)

- [Wave 2 roadmap: requirements 51–100](docs/KERALLM-WAVE2.md)

## KeraLab server workspace and master registry

Open `/lab` for the authenticated data science workspace. Upload private
CSV/JSON/JSONL datasets with source and license metadata, save versioned Python
notebooks, execute trusted code with the real local Pyodide worker, and publish
explicitly shared exact-match challenges with hidden labels and server-scored
leaderboards. The existing offline Studio is still available at
`/studio/index.html#lab`. A configured gateway and bearer token are required
for server persistence. No server-side arbitrary code execution, rewards,
hosted GPU notebooks or closed-data competition compute is claimed.

The new public roadmap view preserves and audits the uploaded 100-feature JSON
without conflating it with the differently numbered Wave 2 PDF. See
[master integration](docs/MASTER-INTEGRATION.md),
[feature registry](docs/roadmap/feature-registry.json) and [API](docs/API.md).

## Combined master integration

The uploaded master seed library is available offline in KeraTools, master
dataset catalog in KeraData, and actual seed comparison in KeraBench. KeraLab
now includes authenticated discussions, replies, votes and contributor-supplied
model cards. See [final integration](docs/FINAL-INTEGRATION.md), the
[contribution guide](CONTRIBUTING.md) and [privacy checklist](docs/DPDP_COMPLIANCE.md).
All source status labels and source-archive hashes are retained. No unauthenticated
prototype records API or demo inference is deployed.

### 30 MB master pack

[Integration audit](docs/MASTER-30MB-INTEGRATION.md): bilingual offline Kerala
district/topic explorer, authenticated JavaScript and Python gateway clients,
and fail-closed browser model artifact / lexical evaluation gates. New custom
weights are not published or registered until verified.

### Cowork workspace

Use the same installable Studio for projects, reusable skills and agent prompts,
scheduled local tasks, Document AI, Token Factory, Sarvam API and consented voice
agents. See [Cowork setup and archive audit](docs/COWORK.md). Cloud services
require server-side credentials; scheduled inference runs only while the app is open.

- [Upstream repository audit and new local SQL / training inspection workflows](docs/UPSTREAM-AUDIT.md)
