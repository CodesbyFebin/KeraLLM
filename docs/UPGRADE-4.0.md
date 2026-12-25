# KeraLLM Ultimate 4.0 — remediation record

Branch: `feat/kerallm-ultimate-4.0` (based on main `424f983`, 20 Dec 2026)
Audit: `KeraLLM-audit-upgrades-futureproof.md` (25 Dec 2026) — 17 findings.

This is a source change record, not a claim that real GPU inference, hosted
providers, voice or browser E2E were exercised. Those remain operator gates
(see "Not verified in this change").

| # | Finding | Change | Evidence in this branch |
|---|---|---|---|
| F1 | Python dependency lockfile | `uv.lock` committed; CI uses `uv sync --frozen`; Docker exports hashed requirements from the lock (`uv export --frozen`) | `uv sync --frozen --extra dev` then `unittest` passes; `uv export` produces hashed requirements |
| F2 | SQLite and PostgreSQL migrations | `agents/migrations.py` — ordered migrations, `schema_migrations` table, applied from `Store.init()` | `tests/test_migrations.py` (fresh DB, legacy DB adoption, new migration once) |
| F3 | Modernize and SHA-pin GitHub Actions | All `uses:` pinned to commit SHAs; checkout v7.0.1, setup-node v7.2.0, setup-python v7.1.0, upload-artifact v7.0.2, download-artifact v8.0.2, pnpm/action-setup v6.1.1, configure-pages v6.0.0, deploy-pages v5.0.1, upload-pages-artifact v5.0.1, codeql-action v4.39.7, setup-kubectl v5.2.0, buildx v4.4.1, login v4.8.0, build-push v7.4.0, setup-uv v10.4.2 | workflow YAML parses; a scan finds 0 unpinned `uses:` |
| F4 | Node and Python runtime matrices | CI: Node 24 + 26, Python 3.12/3.13/3.14; `.nvmrc` 26.15.1; `requires-python >=3.12`; ruff `py312`; Docker node:26 | `tests/test_version.py`; Node 24.24.0 and 26.15.1 runs below |
| F5 | Builds leave a clean Git tree | Next 16 generated `tsconfig.json` / `next-env.d.ts` committed; CI step `git diff --exit-code -- apps/web/tsconfig.json apps/web/next-env.d.ts` after `pnpm build` | `pnpm build` followed by `git status` clean for those files |
| F6 | Container digests, SBOM, provenance | `python:3.12-slim`, `node:26-bookworm-slim`, `postgres:16-alpine`, `redis:7-alpine` pinned by digest; `provenance: true` + `sbom: true`; compose vLLM default `vllm/vllm-openai:v0.36.0` | Dockerfiles/Compose reviewed; image builds run in CI docker-smoke |
| F7 | OpenTelemetry, Prometheus, structured logs | `agents/observability.py`: JSON logs, request IDs, `kerallm_http_requests_total` / `kerallm_http_request_duration_seconds`, `/metrics`, `/ready`, optional OTel via `OTEL_EXPORTER_OTLP_ENDPOINT` | `tests/test_observability.py`; `/metrics` output asserted |
| F8 | Kubernetes hardening | startup/readiness/liveness probes, non-root read-only rootfs, RuntimeDefault seccomp, `automountServiceAccountToken: false`, default-deny NetworkPolicy, web PDB, worker CPU request | manifests parse; probes use `/health`, `/ready`, `/` |
| F9 | Safe SQL dialect parameter handling | `agents/sql.py` quote-aware `?` → `%s` scanner, `%` doubling; `Store.run` uses it | `tests/test_sql.py` (literals, identifiers, comments, dollar quotes, percent) |
| F10 | SQLite WAL mode | `PRAGMA journal_mode=WAL` on SQLite connections | `tests/test_migrations.py` uses file databases |
| F11 | Unused dependencies and metadata | PyJWT is now used by OIDC/JWT auth; pyproject gains license, readme, authors, keywords, classifiers, urls | `pip install -e '.[dev]'` builds; `tests/test_auth.py` |
| F12 | Unify versioning and docs | `4.0.0` in pyproject, root package.json, apps/web package.json, FastAPI app; README/SPEC_COVERAGE say Next.js 16 | `tests/test_version.py` |
| F13 | Deduplicate Malayalam learning audio | Removed 78 duplicated clips + 2 JSON from `apps/web/public/learn/data`; `apps/web/studio/sync-learn.mjs` regenerates from `studio/public/learn/lesson-data` on dev/build | `node apps/web/studio/sync-learn.mjs` restores 78 clips; gitignored |
| F14 | Enforce Node engine requirements | `engines.node >=24` in root and web packages; `.npmrc` `engine-strict=true` | `tests/test_version.py` |
| F15 | OIDC/JWT authentication and token rotation | `agents/auth.py`: static tokens (list = rotation) and JWT (JWKS, public key, HS256; issuer/audience/expiry); `KERALLM_USERS` accepts lists | `tests/test_auth.py` (HS256, RS256 via local JWKS, rotation, fail-closed config) |
| F16 | CI concurrency, timeouts, dependency audits | `concurrency` + `timeout-minutes` on all workflows; `pnpm audit --audit-level moderate`; pip-audit 2.10.1; uv-based audit env | workflow YAML scan; pip-audit run below |
| F17 | CSP for the main application | CSP header for `/`, `/cloud`, `/docs`, `/lab`, `/settings`, `/voice` in `next.config.ts` | build succeeds; header list reviewed |

## Dependency modernization

- npm: next 16.5.2 → 16.5.3, react/react-dom 19.2.9 → 19.3.1, vite 8.4.4 → 8.4.6,
  typescript 5.9.3 → 7.1.2 (equivalent to Dependabot PR #20).
- Actions: checkout v4 → v7.0.1, setup-node v4 → v7.2.0, upload-pages-artifact
  v3 → v5.0.1, build-push-action v6 → v7.4.0 (Dependabot branches #7, #13, #14,
  #16 remain open and are not merged here).
- mcp 1.30 → 2.4.1: server uses `mcp.server.mcpserver.MCPServer`; the stdio
  roundtrip test passes; `CallToolResult.is_error` replaces `isError`.
- pyodide 0.29.3 → 314.0.8: the sandbox stays a classic blob worker in the
  opaque iframe (module workers do not load there); `studio/finish.mjs` copies
  `pyodide.js` and converts `pyodide.asm.mjs` into a classic `pyodide.asm.js`
  (export default → global, `import.meta.url` → `self.location.href`), passed
  as `loadPyodide({createPyodideModule})`. The notebook sandbox browser test
  passes locally with real Python execution and the offline reload leg.
- Still blocked: apache-arrow 17 → 21.2.0 — `@duckdb/duckdb-wasm` has no stable
  release newer than 1.32.0 (1.33.x exists only as dev builds), and Arrow 21
  breaks the DuckDB 1.32 integration; the pair stays at 17.0.0 / 1.32.0.

## Verification run in this branch

```
python -m unittest discover -s tests        # 51 tests, 1 skipped (Redis) on SQLite
python -m ruff check agents inference training tests scripts
python -m coverage run -m unittest discover -s tests && coverage report -m
uv sync --frozen --extra dev                # lockfile install
uv run --no-sync python -m pip_audit --local --skip-editable   # no known vulnerabilities
pnpm install --frozen-lockfile
pnpm typecheck
pnpm test                                   # 42 tests, 41 pass, 1 skipped
pnpm build                                  # then git status: clean
```

Node 24.24.0 and Node 26.15.1 both ran typecheck, tests and build.

## Known advisories accepted temporarily

- Pillow 13.0.0: CVE-2026-137940 (ImageMath divide/modulo crash on a crafted
  mode-I TIFF). Fixed in Pillow 13.1.0, which is not yet published on PyPI
  (checked 25 Dec 2026). KeraLLM only calls `Image.verify()` on uploaded
  PNG/JPEG files and never uses ImageMath. `dependency-audit.yml` ignores this
  one ID with a comment; remove the ignore once the lock resolves >= 13.1.0.

## RC2 verification

See [RC2-VERIFICATION.md](RC2-VERIFICATION.md) for the ONNX offline persistence
check, cache integrity hash, GGUF offline generation, skipped-test inventory and
the remaining release gates.

## Not verified in this change

- Real GPU/model inference, WebGPU/WebLLM, GGUF, ONNX, hosted vLLM/Sarvam calls,
  voice STT/TTS, and browser E2E (`pnpm --filter @kerallm/web test:browser`,
  `test:lab`) were not run here; they need the operator's hardware, weights and
  credentials and remain release gates.
- PostgreSQL migration tests run only in CI (no PostgreSQL service in this
  environment); the migration code path is dialect-neutral and the SQLite path
  is exercised locally.
- Docker image builds are validated by the CI docker-smoke job, not here.
- GitHub Pages preview and the Ultimate 4.0 release tag are not part of this
  branch; the existing tag-triggered workflow remains the release mechanism.
