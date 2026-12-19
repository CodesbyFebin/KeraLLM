# Contributing to KeraLLM

Malayalam, English and Manglish contributions are welcome. Use the existing
monorepo, not the archived unauthenticated Express prototype.

1. Fork and create a feature/fix branch from the desired base.
2. Install `pnpm` dependencies and Python `pip install -e '.[dev]'`.
3. Follow [README](README.md) to configure the real gateway with a private bearer
   token; do not commit tokens or model weights.
4. Run `pnpm test`, `pnpm typecheck`, `pnpm build`,
   `python -m ruff check agents inference training tests scripts`, and
   `python -m unittest discover -s tests -v`. After production build and
   installing Playwright Chromium, run the Studio browser suite and
   `pnpm --filter @kerallm/web test:lab`.
5. Explain the change, actual test evidence and any missing device or provider
   coverage in a pull request. Do not merge against failed checks.

For Malayalam text, preserve intentional joiners and conjuncts, supply native
review and test mobile rendering. Data contributions need source, version,
license, permissions, preprocessing and consent where applicable. Synthetic
fixtures are for tests only. Never publish unmeasured model accuracy,
unverified licenses, fabricated benchmark results or simulated inference.

Publications in KeraLab are authenticated, explicitly shared text and metadata,
not verified artifacts or endorsements. Keep personal data, private data,
credentials and unauthorized material out of publications. For security issues,
use the project's documented private reporting channel if configured.


Read the [Code of Conduct](CODE_OF_CONDUCT.md) and [security policy](SECURITY.md).
Do not report vulnerability details publicly. Run `pnpm test:coverage` for
Node unit coverage and `pnpm test:coverage:python` for Python unit coverage. Preserve the results and disclose skips.
