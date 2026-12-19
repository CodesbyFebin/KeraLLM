# Changelog

Notable changes are recorded here. KeraLLM remains pre-release; this changelog
does not imply a published model checkpoint or a stable API release.

## Unreleased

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

## Earlier work

For the actual commit-by-commit record, see
[commit history](https://github.com/CodesbyFebin/KeraLLM/commits/main).
For supported functionality and gaps, see [spec coverage](docs/SPEC_COVERAGE.md).

No release tag is assigned here until a maintainer chooses and publishes one.
