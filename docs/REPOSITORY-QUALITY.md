# Repository quality and operational checks

This is a source-based remediation of the supplied repository audit, not a new
third-party grade. Metadata and automation do not prove that provider models
are trained, deployed or secure.

| Check | Implementation |
|---|---|
| README badges and social proof | Native workflow badges and links to actual GitHub engagement; no invented metrics |
| Lint / strict typing | Root Ruff config, CI lint, strict TypeScript |
| Manifest metadata | Private root/web packages with Apache-2.0 license, real repository/issue URLs and keywords |
| Security policy | Root SECURITY.md and existing technical notes; GitHub private reporting requires repo enablement |
| Coverage | Node built-in unit coverage; Python branch/line coverage with XML artifact; training/v3 separate tests |
| Updates | Weekly Dependabot for pnpm, Python, Actions, Docker; GitHub Actions pinned to commit SHAs; changes still require review |
| Python reproducibility | Committed `uv.lock`; CI installs with `uv sync --frozen` and Docker exports hashed requirements from the lock |
| Schema changes | Ordered migrations in `agents/migrations.py` recorded in `schema_migrations`; applied at startup for SQLite and PostgreSQL |
| Code scanning | CodeQL JavaScript/TypeScript and Python on main, pull requests and schedule |
| Code ownership | Actual repository owner in CODEOWNERS |
| Community | Changelog, conduct, FAQ, contributing links |
| Container | Root non-root API Dockerfile, matching legacy recipe, corrected web context, CI build/HTTP smoke |
| Release automation | Version-tag gate, unit and browser verification, ZIP and checksum, pre-release only |
| Developer environment | .editorconfig, exact Node version in .nvmrc, Node 22 and 24 matrix |
| Funding | Do not add a sponsor destination until the owner supplies or verifies one |

The Node coverage report measures the source modules loaded by its unit tests,
not every unimported view or WASM runtime. Python coverage measures the configured
packages exercised by unittest, excludes the separately executed training/v3
pipeline, and does not imply live GPU, external provider, or production security
coverage. No arbitrary coverage threshold or invented percentage is used.

## Container verification

```sh
docker build -t kerallm-api:local .
docker run --rm -p 127.0.0.1:8080:8080 kerallm-api:local
# separate shell:
curl --fail http://127.0.0.1:8080/health
```

Health proves gateway/database liveness, not model availability. Use
`docker compose up --build` with a private configured environment for the
full stack. The optional GPU services require actual compatible model weights,
hardware and operator credentials. The CI smoke does not start GPU services.

## Releases

After reviewing passing CI at an intended commit, an authorized maintainer may
choose a semantic version and push a matching tag. The release workflow checks
that the commit is on main, runs Node tests and the actual Pages smoke, packages
the built local preview, verifies its checksum and publishes a pre-release.
No tag is created by normal main pushes.
