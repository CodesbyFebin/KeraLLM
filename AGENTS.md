# KeraLLM contributor orientation

KeraLLM is a private-package monorepo and open-source Malayalam-first AI
workspace, not a published npm library or a released KeraLLM model checkpoint.

- Use the actual README, KeraDocs and source under agents/, apps/web/,
  inference/, training/ and docs/. The static Pages preview is local-only.
- Use Python 3.12, the pinned Node version (.nvmrc), and pnpm from package.json.
  Install with `pnpm install --frozen-lockfile` and `pip install -e '.[dev]'`.
- Run lint, type checking, unit tests, production build and relevant browser
  tests before claiming features work. Record skips and provider/device gaps.
- Preserve owner-scoped authentication, explicit cloud consent and local-only
  inference. Never store credentials in code or fabricate output, model
  results, benchmark scores, voice quality or licensing rights.
- See [SECURITY.md](SECURITY.md), [CONTRIBUTING.md](CONTRIBUTING.md),
  [docs/API.md](docs/API.md), and [docs/SPEC_COVERAGE.md](docs/SPEC_COVERAGE.md).
