# Combined master + ecosystem integration

This update integrates the latest master project and ecosystem assets into the
existing monorepo. See [input inventory](roadmap/final-inputs.json) for source
archive/member hashes. The supplied Archive(1).zip/Archive.zip are identical,
and we.gz/Kerallm+Ecosystem (1).tar.gz are identical. Previous source inventories
and audits remain intact. The newest hashed React/CSS files are also identical
to the corresponding earlier archive assets; independently supplied variants
are inventoried rather than executed.

## Backend and frontends

The master Express prototype exposes unauthenticated generic collection
operations, client-supplied data and a demo fallback. It is intentionally not
deployed. Use the existing FastAPI gateway, Next.js app, browser Studio and
SQLite/PostgreSQL schema. The React archive's pseudo-Python evaluator and
assistant/dialect guesses are not substituted for actual inference. No mock
models, seeded community activity or synthetic benchmark scores are installed.

- `/lab`: private datasets, versioned notebooks, real Python/WASM, published
  exact-match competitions and server scores, now authenticated community
  discussions with replies and real reversible per-account votes.
- `/lab` Models: explicitly published contributor model-card metadata
  (HTTPS artifact URL without query/credentials, revision, license assertion,
  description and limitations). No file fetch, weights, verification or score
  claim is performed by the registry.
- Community posts/cards are visible only to authenticated accounts, not private
  records; publication is opt-in. Owner delete cascades votes and replies; reply
  authors can delete their own replies. Self-votes prohibited. Self-selected
  display names are not verified identities. Production moderation, abuse
  investigation, reporting and immutable audit governance remain blockers.
- `/studio/index.html#tools`: master prompt library has 72 supplied entries and
  **12 distinct texts**. User supplies each placeholder, previews locally and
  explicitly stages into chat. No model request is sent until the user sends
  it. Recent template IDs persist locally, clearable; no placeholder values are
  stored by that feature.
- `#data`: seven catalog entries, 36 synthetic normalization fixtures and
  six unreviewed Manglish seed pairs. Source labels preserved; not training data.
- `#bench`: actual exact-match helper diagnostics against imported seeds.
  Conservative Unicode handling preserves intentional ZWNJ rather than forcing
  the archive's desired folds. Limited known-word transliteration does not
  pretend to translate full sentences. Actual mismatches are displayed, not
  adjusted to create a score. These comparisons are not model evaluations.
- The imported master architecture/API planning docs are represented in the
  existing [master target](MASTER-SPEC-TARGET.md) and [integration audit](MASTER-INTEGRATION.md);
  current API docs remain authoritative. The [privacy engineering checklist](DPDP_COMPLIANCE.md)
  and [contribution guide](../CONTRIBUTING.md) are adapted from uploaded material.
- The master social-preview image is not required for app execution; its duplicate
  paths are inventoried without serving or claiming visual rights. No archived
  environment file, data DB or dependencies are copied over the working stack.

## Remaining gaps

No isolated hosted GPU execution, live Malayalam ASR/TTS model or Pipecat
validation, verified model checkpoint, creator payments, independent artifact
verification, formal compliance approval or licensed external data partnerships
are claimed. All previous roadmap release gates remain separately traceable.

## Additional Control Center and Workspace uploads

The three late-arriving archives (Workspace 8, Control Center and Ecosystem 2)
are included in the same source inventory. The Control Center's four
checklists are adapted as 50 neutral review tasks, with real browser-local
persistence, export and reset. The workspace's master dashboard shows actual
authenticated resource counts and audited roadmap statuses, with searchable
module navigation. Unauthenticated users see no workspace data. Checkmarks
are self-reported planning records, not legal compliance, funding,
incorporation, or training verification. The source's specific statutory
dates, tax/fee claims, contract drafts and grant eligibility are not deployed
as legal guidance; current qualified review is required. The distinct React
wrapper variants contain synthetic reply, generated evaluation and
pseudo-Python routines and are not substituted for the real providers.

## 30 MB master pack
See [30 MB integration audit](MASTER-30MB-INTEGRATION.md) and [all 486 file
hashes](roadmap/master-30mb-inputs.json). The district explorer and SDKs are
functional, and browser artifact/lexical evaluation gates fail closed.
The synthetic corpus and duplicate SEO pages are excluded from training,
benchmark quality claims and public deployment.
