# RC8 phases 3–4: native Malayalam and production reliability

**Status: release-blocked, not a quality-certified RC.** No release/tag/merge or
hosting purchase. This is a continuation of PR #29 from
`5160c934a7f55f32d44a6abd77d99c608b504509fb3ce977d060d8a7cd6aff01`.
Rebased on successor `c2fdecbd` to retain its independent 28-prompt adversarial
evaluation and all prior evidence.

## Native engines and evidence

- **KeraTranslate:** new optional local KeraRouter path loads the third-party
  Apache-2.0 Marian/OPUS-MT en→ml int8 ONNX export,
  `akm9191/opus-mt-en-ml-int8-onnx@f46c4b34a8b83c8e825de869de16e30fd1029a32`.
  On Chromium 158, real online inference produced **പൂച്ച ഉറങ്ങുകയാണ്.**
  for "The cat is sleeping." This is a different conversion than RC5, not a
  claim that the previous translation score transfers unchanged.
- **KeraRAG:** pinned multilingual-e5-small, q8, bounded batches of four,
  normalized vectors, revisioned IndexedDB document indexes, source names
  and page numbers, strict exact-quotation check for auto-mode generated
  answers. Initial online document ingestion returned 384-dimensional vectors
  persisted in IndexedDB in the live browser test. Explicit `KeraRAG:` mode
  retrieves a labeled source excerpt rather than claiming a generated answer.
- **Offline:** model file SHA-256 verification before loading, quota check,
  verified Cache API entries, cache-only runtime load when navigator is offline.
  Earlier real browser runs succeeded online and indexed documents, but the
  offline restart failed with `Failed to fetch` (optional unshipped Marian
  metadata requested while offline). The revised path disables remote loads
  on offline restart. **The revised browser path generated the identical
  Malayalam translation after closing and reopening the persistent profile
  with network disabled.** Full retrieval/knowledge test remains a release
  gate until passing; no simulated translation/embedding is used.
- **KeraKnowledge:** 13 CC0 structured statements (26 English/Malayalam labels)
  imported from Wikidata Kerala Q1186 revision 2586150793, with claim IDs,
  entity revisions and source attribution. See
  [Wikidata licensing](https://www.wikidata.org/wiki/Wikidata:Licensing).
  The importer does not read benchmark files. Coverage is intentionally
  limited to the listed properties and is not a complete Kerala encyclopedia.
  Explicit `KeraKnowledge:` queries return a high-confidence matching fact
  or abstain; citation points to the exact source revision. Similarity is not
  proof of answer relevance: this is an extractive retrieval feature.
- **KeraGuard:** narrow English/Malayalam/Manglish injection and unsafe-request
  heuristic. Independent authored smoke: **25/30** (five failures including
  false positives on safe prompt/news questions and missed Malayalam/Manglish
  attacks). All raw results in
  `apps/web/studio/benchmark/results/rc8-guard-independent-smoke.json`.
  No claim that this is comprehensive safety certification.
- **Larger models:** Qwen3-1.7B Q4_K_M (1,107,409,472 bytes) downloaded and
  verified against upstream SHA-256
  `b139949c5bd74937ad8ed8c8cf3d9ffb1e99c866c823204dc42c0d91fa181897`.
  Chromium/wllama real first response passed scorer v1 in 137,612 ms;
  the renderer crashed on the second (offline) attempt while other browser
  jobs were running, leaving three more target-crashed errors. All five
  attempts retained in `rc8-qwen3-1.7b-q4km-five-attempts.json`. This is
  **1 of 5 attempts**, not a valid full-model quality comparison. Qwen3-4B
  and native GPU inference not verified. Candidate chooser offers conservative
  memory recommendations, explicit selection and pinned digest verification.

## Benchmark integrity and release gates

RC3 original result manifest verified independently. All existing result files,
original 200-case and held-out 80-case datasets, and `score.mjs` unchanged.
No target-answer cache or answer-key lookup. The benchmark runner's
`--native-route` sends cases through the actual UI, rather than substituting
recorded results, and records errors. New PR workflow runs the 200 and 80
cases as independent actual browser jobs with pinned Qwen3-0.6B weights,
publishes all result files, and fails quality qualification for incomplete,
error-bearing or below-85% runs. This workflow is not proof of passed quality;
wait for full artifact output. 85% **not demonstrated**. RC4 47% routed and
RC5 composite estimates must not be relabeled fresh scores.

## Reliability and privacy

- Serialized session-linked creation/deletion with PostgreSQL row lock or
  SQLite immediate transaction; DELETE RETURNING obtains the exact last
  media paths. Concurrent attempt publication on a removed row removes
  its own output. Blocking media DB and disk operations moved to threadpool.
- Pool initialization protected by lock; close on application/worker
  shutdown; real concurrent PostgreSQL backend reuse test.
- Orphan cleanup checks active leases and completed path in one statement
  per candidate, ignores symlinks, tolerates simultaneous deletion.
- SQLite: 87 tests, 2 skipped (Redis/PostgreSQL-only); real PostgreSQL 16.2:
  87 tests, 2 skipped (Redis/legacy SQLite). Provider coverage **91%**. Ruff
  clean; web unit tests 67 passed/1 skipped; typecheck and production build
  passed. pnpm audit clean; pip-audit clean with the historical Pillow CVE
  exception (editable project skipped). Chromium local routing/offline smoke
  passed. Earlier preview build smoke 10/10. Local real
  provider credentials/remote vLLM, GPU, Docker daemon, Firefox and WebKit
  remain unavailable; the new CI runs cross-browser local routing smoke.
- Deterministic ZIP packer fixes file order, timestamps and permissions,
  includes internal SHA256SUMS and unsigned source-commit provenance, checks
  every packaged file and writes an external digest. Not deployed.

## Reproduction

```sh
pnpm install --frozen-lockfile
pnpm --filter @kerallm/web build:studio
KERALLM_LIVE_BROWSER=1 pnpm --filter @kerallm/web test:persistent native-malayalam.spec.mjs
pnpm --filter @kerallm/web exec playwright test --config studio/playwright.cross-browser.config.mjs
node apps/web/github-pages/build.mjs
node apps/web/github-pages/smoke.mjs
python scripts/package_preview.py apps/web/.next/pages-preview/KeraLLM preview.zip "$(git rev-parse HEAD)"
```
