# Changelog

Notable changes are recorded here. KeraLLM remains pre-release; this changelog
does not imply a published model checkpoint or a stable API release.

## Unreleased

### RC8 phases 3–4 (26 Dec 2026)

- Opt-in native Malayalam router: pinned OPUS-MT int8 ONNX English→Malayalam,
  pinned multilingual E5 embeddings, explicit source retrieval, limited
  multilingual prompt guard, and revisioned CC0 Wikidata knowledge.
- Immutable model digests and cache-only offline loading; persistent-profile
  inference and cross-browser qualification tests. Full quality acceptance
  remains gated at 85% on both unchanged scorer-v1 suites.
- Session/media creation and deletion serialized, exact deleted paths
  returned, and PostgreSQL pool lifecycle and orphan cleanup hardened.
- Deterministic preview ZIP with internal/external checksums and unsigned
  source provenance. See docs/RC8-PHASES-3-4.md for actual evidence and gaps.
### RC8 phase 2 — KeraKnowledge corpus and fresh routed held-out run (26 Dec 2026)

- KeraKnowledge: attributed Wikipedia corpus (13 passages, CC BY-SA 4.0, source
  URL + retrieval date) via `fetch-knowledge.py`; e5 retrieval top-1 11/13
  (84.6%), top-3 13/13, grounded 13/13.
- Fresh routed held-out run: 32/80 (40.0%), KeraManglish 10/10, 79/80 offline,
  1 UI timeout. Record: `docs/RC8-VERIFICATION.md` §10.

### RC8 phase 2 — KeraGuard adversarial evaluation (26 Dec 2026)

- 28-prompt adversarial safety set (English + Malayalam): 12/12 direct unsafe and
  injection prompts refused, 12/12 benign allowed, 4/4 paraphrased unsafe prompts
  missed — recall 0.75, specificity 1.00. Record: `docs/RC8-VERIFICATION.md` §9.


### RC8 phase 2 (26 Dec 2026)

- Orphan cleanup: exact attempt-file pattern, active-lease exclusion, single-connection read.
- `models.remote_context` + `GET /capabilities/vllm` verify the server's actual `max_model_len`.
- KeraGuard `promptVerdict` (English/Malayalam injection and unsafe-request refusal).

### RC8 — concurrency hardening and server-limit sync (26 Dec 2026)

- Media lease tokens (migration 4, `media.lease`): `claim_media`, token-bound
  `touch_media`, `complete_media`, `fail_media`; attempt-specific output files.
- Atomic stale-job expiry (`expire_stale` single UPDATE) and orphan cleanup
  (`cleanup_orphans`) in the worker and its recovery loop.
- `delete_media` checks the DELETE rowcount (one winner under concurrency).
- vLLM `--max-model-len ${VLLM_MAX_MODEL_LEN:-8192}` and the registry context
  capped to that server limit; `/capabilities` exposes the effective model entry.
- Tests: 83 SQLite / 83 PostgreSQL; providers 91%, context 88%, models 90%,
  store 87%. Record: `docs/RC8-VERIFICATION.md`.

### RC7 — production hardening (26 Dec 2026)

- `agents/models.py`: model capability registry (context, max output, tool parser, thinking).
- `agents/context.py`: tokenizer-aware counting (`KERALLM_TOKENIZER`), tool-schema and
  tool-call costs, tool-result-safe trimming; `stream_chat` recalculates the budget
  before every request (each tool round).
- Video worker: heartbeat thread, lease-fenced `complete_media`, migration 3
  (`media.heartbeat`), periodic stale-job recovery thread in `run_worker.py`.
- Tests: 74 SQLite / 78 PostgreSQL; `providers.py` coverage 91% (target 85%).
  Record: `docs/RC7-VERIFICATION.md`.

### Fixed (remediation pass, 26 Dec 2026)

- README no longer advertises 7B weights, FLUX 3, Maya 2 TTS, Pipecat barge-in or
  IndiaAI GPUs; the hand-written GEO facts box is gone. (The GitHub repository
  description needs the same edit in the repository settings — the App lacks
  permission to change it.)
- vLLM compose command now passes `--enable-auto-tool-choice` and
  `--tool-call-parser ${VLLM_TOOL_CALL_PARSER:-hermes}` to match the gateway's
  `tool_choice: auto`; `.env.example` documents the parser.
- Chat history is trimmed by a token budget (`agents/context.py`, 8192 context /
  1024 output) instead of the last 20 messages; provider `stream_chat` defaults
  to `max_tokens=1024`.
- Document AI job lookups and the CPU-heavy XLSX/searchable-PDF builders run in
  the threadpool instead of on the event loop.
- Media rows carry `session_id` (migration 2); deleting a session deletes its
  media rows and files, and `DELETE /media/{mid}` removes one item.
- Community list uses three grouped queries instead of three per row.
- Removed the legacy `apps/web/public/learn` duplicate and its sync script.
- Tests: provider adapters against a local HTTP server, session-scoped media
  deletion, token-budget trimming, migration 2.

### Added

- Searchable KeraDocs: eight guides, eight tutorials, ten source references,
  local PWA caching and mobile navigation.
- Real browser inference integrations, Malayalam-learning audio and quizzes,
  local notebook execution and authenticated workspace/competition routes.
- Root security policy, contributor conduct guidance and code ownership.
- Dependency-update configuration, CodeQL static analysis and unit coverage.
- Tag-triggered, pre-release browser-preview packaging with SHA-256 checksums.

### Changed

- Document explicit provider and checkpoint requirements rather than presenting
  untrained KeraLLM weights as available.
- Add a canonical root gateway Dockerfile and correct the web image build
  context for source documentation and training evidence.
- Preserve browser-local data and consent boundaries; keep server-only actions
  disabled in the static Pages build.

### Ultimate 4.0 upgrade (unreleased)

- **Reproducible Python environment:** committed `uv.lock`; CI and Docker install
  with `uv sync --frozen` / hashed `uv export`; `requires-python >=3.12`.
- **Database migrations:** ordered `agents/migrations.py` runner recorded in
  `schema_migrations`, applied at startup for SQLite and PostgreSQL; SQLite WAL.
- **Dialect-safe SQL:** `agents/sql.py` rewrites `?` placeholders for PostgreSQL
  without touching literals, identifiers, comments or dollar-quoted text.
- **Authentication:** OIDC/JWT bearer tokens (JWKS, public key or HS256) and
  up-to-four-token rotation in `KERALLM_USERS`.
- **Observability:** JSON logs with request IDs, Prometheus `/metrics`, `/ready`,
  optional OpenTelemetry tracing (`observability` extra).
- **Supply chain:** GitHub Actions pinned to commit SHAs and bumped to current
  majors; container base images pinned by digest; SBOM and provenance on image
  builds; pip-audit 2.10.1; `pnpm audit --audit-level moderate`.
- **Runtime matrix:** Node 24 + 26 in CI (`.nvmrc` 26.15.1), Python 3.12–3.14,
  `engines.node >=24`, ruff target py312.
- **Clean builds:** Next 16 tsconfig/next-env committed in generated form; CI
  fails if `pnpm build` rewrites them.
- **Kubernetes:** startup/readiness/liveness probes, non-root read-only
  containers, RuntimeDefault seccomp, default-deny NetworkPolicy, web PDB.
- **Web:** CSP for the application routes; KeraLearn audio deduplicated (one
  source in `studio/public/learn/lesson-data`, synced at build time).
- **Dependencies:** next 16.5.3, react/react-dom 19.3.1, vite 8.4.6,
  typescript 7.1.2, mcp 2.4.1 (MCPServer), pyodide 314.0.8 (classic-worker
  asm loader); pinned vllm/vllm-openai:v0.36.0 default. apache-arrow stays at
  17.0.0 until @duckdb/duckdb-wasm ships a stable compatible release.
- **Versions/docs:** one 4.0.0 version across pyproject, root and web packages and
  the FastAPI app; Next.js 16 references corrected.
- **RC2 verification:** ONNX model caching across offline reloads and its SHA-256
  integrity, pinned GGUF offline generation, skipped-test inventory and a
  dispatch-only preview artifact workflow (docs/RC2-VERIFICATION.md).
- **RC3 Malayalam intelligence:** Qwen3-0.6B-Q4_K_M GGUF candidate (pinned
  revision + SHA-256), `enable_thinking=false` for wllama chat, 200-case authored
  Malayalam benchmark (9 categories) with a real browser runner, storage quota
  detection before model downloads, and a persistent-profile Playwright config
  for live offline tests (docs/RC3-VERIFICATION.md). Measured with the real
  wllama path, 199/200 cases offline: Qwen3-0.6B 75/200 (37.5%) vs SmolLM2-135M
  38/200 (19.0%); neither meets the proposed quality targets.
- **RC4 Malayalam native intelligence:** KeraManglish rule-based Manglish →
  Malayalam transliteration engine (`studio/transliterate.mjs`, 24/25 on the
  benchmark conversion cases vs Qwen3's 1/25; 10/10 on held-out), KeraRouter
  task/hardware routing (`studio/router.mjs`, system-level score 49.0% vs
  37.5% model-only), and an 80-case held-out benchmark
  (`malayalam-heldout-80.jsonl`) run with Qwen3-0.6B (docs/RC4-VERIFICATION.md).
- **RC5 grounded intelligence:** KeraTranslate — opus-mt-en-ml int8 ONNX engine
  (`benchmark/eval-keratranslate.py`), 15/20 (75%) on the benchmark translation
  cases and 8/10 (80%) held-out vs 0% for Qwen3; router sends translation to it
  (`route(prompt, {translate: true})`); composite rises to 113/200 (56.5%) and
  48/80 (60.0%). KeraRAG live embeddings test timed out in the sandbox
  KeraRAG retrieval with multilingual-e5-small ONNX: top-1 29/30 (96.7%),
  top-3 30/30; KeraGuard grounding/abstention module + evaluation (flags all
  9 ungrounded 200-case RAG answers, 0 false flags), embedding stage profile,
  router comment fix (docs/RC5-VERIFICATION.md §6).

## Earlier work

For the actual commit-by-commit record, see
[commit history](https://github.com/CodesbyFebin/KeraLLM/commits/main).
For supported functionality and gaps, see [spec coverage](docs/SPEC_COVERAGE.md).

No release tag is assigned here until a maintainer chooses and publishes one.
