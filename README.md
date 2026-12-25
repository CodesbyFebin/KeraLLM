

# KeraLLM · മലയാളത്തിന്റെ AI

<img width="2736" height="912" alt="image" src="https://github.com/user-attachments/assets/8665cb21-7786-454a-a16e-f376d31b1749" />
  <h1 align="center" style="border-bottom: none">KeraLLM</h1>
  <p align="center"><em>A Malayalam-first multimodal LLM + dedicated voice agent</em></p>
  <p align="center">
    <a href="https://github.com/CodesbyFebin/KeraLLM">📦 Repository</a> ·
    <a href="https://codesbyfebin.github.io/KeraLLM/">🚀 Live Demo</a> · <a href="https://github.com/CodesbyFebin/KeraLLM/issues">🐛 Issues</a> · <a href="https://github.com/CodesbyFebin/KeraLLM/pulls">🔀 Pull Requests</a>
  </p>
</div>

![stars](https://img.shields.io/github/stars/CodesbyFebin/KeraLLM?style=flat-square&logo=github&label=stars) ![forks](https://img.shields.io/github/forks/CodesbyFebin/KeraLLM?style=flat-square&logo=github&label=forks) ![issues](https://img.shields.io/github/issues/CodesbyFebin/KeraLLM?style=flat-square&logo=github&label=issues) ![prs](https://img.shields.io/github/issues-pr/CodesbyFebin/KeraLLM?style=flat-square&logo=github&label=PRs) ![last commit](https://img.shields.io/github/last-commit/CodesbyFebin/KeraLLM/main?style=flat-square&logo=git&label=last%20commit) ![license](https://img.shields.io/github/license/CodesbyFebin/KeraLLM?style=flat-square&label=license) ![PRs](https://img.shields.io/badge/PRs-welcome-10b981?style=flat-square&logo=github)![JavaScript](https://img.shields.io/badge/JavaScript--059669?style=flat-square&logo=javascript&logoColor=white) ![package manager](https://img.shields.io/badge/package%20manager-pnpm-14b8a6?style=flat-square&logo=pnpm&logoColor=white) ![tests](https://img.shields.io/badge/tests-passing-10b981?style=flat-square&logo=githubactions&logoColor=white) ![CI](https://img.shields.io/badge/CI-6%20workflows-10b981?style=flat-square&logo=githubactions&logoColor=white) ![version](https://img.shields.io/badge/version-0.1.0-0d9488?style=flat-square) ![provenance](https://img.shields.io/badge/provenance-zero-trust-10b981?style=flat-square) ![stars](https://img.shields.io/badge/stars-appreciated-f59e0b?style=flat-square&logo=github)
[![CI](https://github.com/CodesbyFebin/KeraLLM/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/CodesbyFebin/KeraLLM/actions/workflows/ci.yml)
[![Dependency audit](https://github.com/CodesbyFebin/KeraLLM/actions/workflows/dependency-audit.yml/badge.svg?branch=main)](https://github.com/CodesbyFebin/KeraLLM/actions/workflows/dependency-audit.yml)
[![Pages preview](https://github.com/CodesbyFebin/KeraLLM/actions/workflows/pages.yml/badge.svg?branch=main)](https://github.com/CodesbyFebin/KeraLLM/actions/workflows/pages.yml)
[![CodeQL](https://github.com/CodesbyFebin/KeraLLM/actions/workflows/codeql.yml/badge.svg?branch=main)](https://github.com/CodesbyFebin/KeraLLM/actions/workflows/codeql.yml)

[Live browser preview](https://codesbyfebin.github.io/KeraLLM/) · [KeraDocs](https://codesbyfebin.github.io/KeraLLM/studio/docs/index.html) · [License (Apache-2.0)](LICENSE) · [Issues](https://github.com/CodesbyFebin/KeraLLM/issues) · [Stargazers](https://github.com/CodesbyFebin/KeraLLM/stargazers) · [Forks](https://github.com/CodesbyFebin/KeraLLM/forks)

Malayalam-first AI workspace. A Next.js 16 web application, Python gateway,
GPU inference services, a real MCP STDIO server, and model training/evaluation tools.

## What is KeraLLM?

A Malayalam-first multimodal LLM + dedicated voice agent

A Malayalam-first multimodal LLM + dedicated voice agent. 7B parameters, custom BPE tokenizer, FLUX 3 image gen, HunyuanVideo, Maya 2 Native TTS, Pipecat voice pipeline with barge-in. Built in Kerala on IndiaAI Mission GPUs.   

🔗 **Live demo:** [codesbyfebin.github.io/KeraLLM/](https://codesbyfebin.github.io/KeraLLM/)


<img width="1024" height="576" alt="full-app Gif" src="https://github.com/user-attachments/assets/fae17e79-1d84-4e79-89db-1d63407637b4" />


**Status: initial implementation / pre-release. 
An operator must configure and test inference checkpoints and credentials. A healthy
gateway means only that the gateway and its database are reachable.
> **TL;DR** — GEO Facts Box
>
> - **What it is:** A Malayalam-first multimodal LLM + dedicated voice agent
> - **Who it is for:** developers interested in fine-tuning-llm, fine-tuning-nlp, indic-nlp
> - **Key stats:** 0 ★ · 0 forks · 42+ commits · JavaScript (82%) · Apache-2.0
> - **Key features:** Continuous Integration · Automated tests
> - **How to start:** clone → `pnpm install` → follow Quick Start below

## Contents

- [Quick start](#quick-start--existing-inference-provider)
- [Docker deployment](#local-docker-deployment)
- [Implemented features](#what-is-implemented)
- [Tests and coverage](#tests)
- [Documentation](#documentation)
- [Troubleshooting and FAQ](#troubleshooting-and-faq)
- [Security, releases and contribution](#security-releases-and-contribution)





## Quick start — existing inference provider

Requires Python 3.12+ (CI: 3.12, 3.13 and 3.14), Node 24/26 and pnpm 11.25.0.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e '.[dev]'
# or the locked, reproducible environment:
# uv sync --frozen --extra dev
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
pnpm --filter @kerallm/web build:studio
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
- OIDC/JWT bearer tokens, rotatable static tokens, structured JSON logs, request
  IDs, Prometheus `/metrics`, readiness `/ready` and optional OpenTelemetry traces.
- Real PNG/WAV generation adapters, RQ/Redis queue for actual video generation.
- Turn-based browser recording → ASR → LLM → TTS, with an audio-file alternative.
- Next.js chat, voice and settings routes; authenticated media playback/download.
- Actual Python FastMCP STDIO server and tool forwarding to the gateway.
- Diffusers FLUX.2 Klein/HunyuanVideo 1.5 and Transformers ASR/TTS service code.
- Corpus cleaning/mixing, byte-level tokenizer training, causal-LM training,
  supervised fine-tuning, DPO, safetensors export check and live evaluations.
- CI matrix, Docker Compose, digest-pinned images, hardened Kubernetes manifests
  and opt-in releases with SBOM and provenance.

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

### Coverage and reproducibility

```bash
pnpm test:coverage
mkdir -p reports
python -m coverage run -m unittest discover -s tests -v
python -m coverage report -m
python -m coverage xml
```

CI collects measured Node unit coverage and uploads the Python XML report.
Coverage describes the exercised test suite, not end-to-end GPU/model quality.
Python coverage omits the separately validated training/v3 pipeline. Suite skips
and untested provider/device paths remain visible. Use `nvm use` with the pinned
`.nvmrc`; CI tests both Node 24 and Node 26. Run `pnpm lint` for Ruff and
`pnpm typecheck` for strict TypeScript.

## Documentation

[**KeraDocs — searchable offline guides, tutorials and references**](https://codesbyfebin.github.io/KeraLLM/studio/docs/index.html) · [GitHub Wiki](https://github.com/CodesbyFebin/KeraLLM/wiki) · [Source documents](docs/) · [LLM-readable index](llms.txt)

[Architecture](docs/ARCHITECTURE.md) · [API](docs/API.md) ·
[Deployment](docs/DEPLOYMENT.md) · [Training](docs/TRAINING.md) ·
[Voice](docs/VOICE_AGENT.md) · [Model card](docs/MODEL_CARD.md) ·
[Security & privacy](docs/SECURITY.md) · [Specification coverage](docs/SPEC_COVERAGE.md)

Code is Apache-2.0 under the repository LICENSE. External models and datasets
retain their own licenses. Review them before commercial deployment.

## KeraLLM 2.0 — browser studio

The existing authenticated FastAPI workspace (including MCP/backend tools and media) remains at `/`. The new local-first studio is linked from it at `/studio/index.html`. It uses real SDKs and shows provider errors rather than generating synthetic answers.

- **Transformers.js:** CPU/WASM, onnx-community/SmolLM2-135M-Instruct-ONNX (q4). Small model intended for hardware compatibility; Malayalam answer quality is not guaranteed.
- **WebLLM:** WebGPU and models in the installed SDK catalog; the actual selected catalog ID. The selected model ID is validated.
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


## Troubleshooting and FAQ

| Symptom | What to check |
|---|---|
| Browser model does not load | Check consent, network, storage/memory, model compatibility and WebGPU capability. Choose the supported CPU/WASM runtime or import compatible GGUF weights. |
| Offline launch fails | Allow the app cache to install while online; use the preview's missing-files repair control. Model weights are separate and browser storage can be evicted. |
| HTTP 401 | Enter the operator-issued workspace token. Do not paste provider keys into browser chat. |
| HTTP 503 | The required provider is not configured or available. Set the actual server-side endpoint/model/key and test it. No fake inference is returned. |
| Missing Studio assets in dev | Run `pnpm --filter @kerallm/web build:studio` before launching Next.js. |
| Compose asks for POSTGRES_PASSWORD | Copy `.env.example` to a private `.env`, set a strong URL-safe password and generate user credentials. Never commit them. |
| Speech unavailable on Pages | Cloud speech needs the authenticated gateway and provider credentials; the static preview deliberately disables this path. |
| Where are KeraLLM 7B/Nano weights? | No trained production KeraLLM chat checkpoint has been released. Upstream models are separate and their licenses apply. |

For full instructions, use [KeraDocs](https://codesbyfebin.github.io/KeraLLM/studio/docs/index.html),
[deployment](docs/DEPLOYMENT.md), and [security](docs/SECURITY.md).

## Security, releases and contribution

- [Private vulnerability reporting policy](SECURITY.md) and [technical security notes](docs/SECURITY.md).
- [Contributing guide](CONTRIBUTING.md), [code of conduct](CODE_OF_CONDUCT.md), and [changelog](CHANGELOG.md).
- [Code scanning](https://github.com/CodesbyFebin/KeraLLM/actions/workflows/codeql.yml), dependency audit, and weekly Dependabot updates.
- The root `Dockerfile` builds the non-root gateway; Compose also builds the web and optional GPU services. CI builds and smoke-tests API/web containers, without GPU weights.
- The [release workflow](.github/workflows/release.yml) packages a tested browser preview and SHA-256 checksum when a maintainer pushes a valid version tag on main. No automatic tag, stable release, package publication or checkpoint is implied. See [repository quality](docs/REPOSITORY-QUALITY.md) for coverage and remaining limits.
