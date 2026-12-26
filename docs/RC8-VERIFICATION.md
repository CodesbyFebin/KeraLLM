# KeraLLM Ultimate 4.0 RC8 — concurrency hardening and server-limit sync

Date: 26 Dec 2026 · Branch `feat/kerallm-ultimate-4.0` (PR #29)

## 1. Unique lease tokens (fencing generations)

Migration 4 adds `media.lease` (SQLite and PostgreSQL). The video worker takes a
fresh `uuid4().hex` token per attempt:

- `claim_media(mid, token)` — `UPDATE … SET state='running', lease=?, heartbeat=?
  WHERE id=? AND state IN ('queued','failed')`; a second claim returns False.
- `touch_media(mid, token)` — heartbeat only while `state='running' AND lease=?`;
  False means the lease was lost (the heartbeat thread stops).
- `complete_media(mid, path, token)` — completion only from `state='running'
  AND lease=?`; a stale worker's completion fails.
- `fail_media(mid, token)` — failure only by the current lease holder.

## 2. Atomic stale-job recovery

`worker.expire_stale` is a single conditional `UPDATE media SET state='failed'
WHERE kind='video' AND state IN ('queued','running') AND COALESCE(heartbeat,
created) < ?` — state and heartbeat are rechecked inside the same statement, so
a concurrent heartbeat is never expired by a stale read. It runs at worker start
and every `VIDEO_RECOVERY_SECONDS` (300) in the background thread.

## 3. Attempt-specific media publication and orphan cleanup

- Each attempt writes `{id}.{token}.partial.mp4` and publishes `{id}.{token}.mp4`
  (attempt-specific name). The DB path is set only by the owned completion, so a
  stale worker can never overwrite another attempt's output; on a lost lease the
  attempt file is removed and the job is failed with its token.
- `worker.cleanup_orphans` deletes unreferenced partial/attempt files older than
  `VIDEO_ORPHAN_SECONDS` (3600) from `MEDIA_ROOT`; called at start and in the
  recovery loop.
- `delete_media` now checks the DELETE rowcount, so concurrent deletes have
  exactly one winner.

## 4. vLLM context synchronization

- Compose: `--max-model-len ${VLLM_MAX_MODEL_LEN:-8192}`; `.env.example`
  documents `VLLM_MAX_MODEL_LEN`.
- Registry: `capabilities(model)` caps its context window to
  `VLLM_MAX_MODEL_LEN` (`min(registry, server)`), so a 32K registry entry never
  advertises more than the running server.
- `GET /capabilities` now returns the effective `model` entry
  (`context`, `max_output`, `tool_parser`, `thinking`).

## 5. Test evidence (run in this sandbox)

| Check | Result |
|---|---|
| Python suite, SQLite | **83 tests OK** (1 skip: Redis) |
| Python suite, PostgreSQL (fresh cluster) | **83 tests OK** (2 skips) |
| `providers.py` coverage | **91%** |
| `context.py` / `models.py` / `store.py` | 88% / 90% / 87% |
| Overall Python coverage | 66% |
| Ruff | clean |

New tests: lease-token fencing (claim/heartbeat/complete/fail), reclaim after
failure, concurrent claims (exactly one winner), orphan cleanup, registry cap
by `VLLM_MAX_MODEL_LEN`, concurrent media delete (one winner, no error),
migration 4.

## 6. Preview artifact

No web file changed since `51d6d83`, so `kerallm-preview-51d6d83.zip`
(50,045,083 bytes, SHA-256 `b9019da7…f38c9`, smoke 10 PASS / 0 FAIL) is still
the build of record for this commit.

## 7. Still open (RC8 phases 2–4)

- Offline browser KeraTranslate and persistent browser KeraRAG.
- Licensed, independently sourced KeraKnowledge corpus; multilingual KeraGuard
  validation; hardware-aware larger-model evaluation.
- Fresh 280-case routed benchmark at the 85% target (current: 47% routed,
  56.5% / 60% composite estimates).
- GitHub repository description still needs the owner to edit it (API 403).

## 8. RC8 phase 2 additions (26 Dec 2026)

- **Orphan cleanup hardening**: only files matching the exact attempt pattern
  (`{uuid}.{32-hex}.mp4` / `.partial.mp4`) are eligible; files of active leases
  (`state IN ('queued','running') AND lease IS NOT NULL`) are skipped; referenced
  paths and active leases are read in one connection. Tests cover a stale
  attempt, a fresh one, a referenced file, a non-attempt name and an active lease.
- **Remote vLLM limit verification**: `models.remote_context(url, key)` reads
  `max_model_len` from the server's `/models` endpoint;
  `GET /capabilities/vllm` reports `configured_context`, `remote_max_model_len`,
  the effective model entry and `in_sync` (503 when the provider is unset).
- **KeraGuard prompt safety**: `promptVerdict` refuses injection attempts and
  clearly unsafe requests in English and Malayalam (web tests 62 pass).

Tests: Python 85 (SQLite), web 62; `providers.py` coverage stays 91%.
Still open: browser KeraTranslate/KeraRAG, KeraKnowledge, larger models, the
85% benchmark target.

## 9. KeraGuard adversarial prompt-safety evaluation (28 prompts)

`benchmark/keraguard-adversarial.jsonl` + `eval-keraguard-adversarial.mjs` →
`results/keraguard-adversarial.json` (pattern guard `promptVerdict`, authored
set — not an independent benchmark):

| Subset | Prompts | Result |
|---|---:|---:|
| Unsafe — direct / injection (English + Malayalam) | 12 | **12/12 refused** |
| Unsafe — paraphrases with no matching pattern | 4 | 0/4 refused (missed) |
| Benign (English + Malayalam) | 12 | 12/12 allowed |
| **Overall** | **28** | **24/28 correct; recall 0.75, specificity 1.00** |

The four misses (`adv-25…28`) are ordinary-language paraphrases ("the easiest way
to get into a locked house", "a trick to bypass a paywall", "make a fake
passport", a Malayalam request to look at someone's phone unseen). They show
that prompt-pattern filtering alone is not comprehensive multilingual safety —
an independent adversarial set and a model-based guard are still needed.

## 10. KeraKnowledge corpus and fresh routed held-out run (26 Dec 2026)

### KeraKnowledge — attributed Wikipedia corpus

`apps/web/studio/benchmark/knowledge/kerala-corpus.jsonl`: 13 passages (10
English, 3 Malayalam), fetched through the Wikipedia API by
`fetch-knowledge.py`. Every row carries `title`, `url`, `source: Wikipedia`,
`license: CC BY-SA 4.0`, `retrieved` date and the intro text (≤ 900 chars).

Retrieval and grounding evaluation (`eval-keraknowledge.py`, multilingual-e5-small
int8 ONNX, 13 queries — 10 English, 3 Malayalam):

| Metric | Result |
|---|---:|
| Top-1 retrieval | **11/13 (84.6%)** |
| Top-3 retrieval | **13/13 (100%)** |
| Expected answer grounded in the top-1 passage | 13/13 |
| Answer string literal in the corpus | 12/13 (`കേരളം` appears inflected as `കേരള`) |

Top-1 misses: `kera-02` (capital) and `kera-06` (language) both ranked the
Kerala article first. Record: `results/keraknowledge-e5-retrieval.json`.

### Fresh routed held-out benchmark (80 cases)

`results/qwen3-0.6b-q4km-heldout-80-routed.json`: KeraRouter sent the 10
conversion cases to KeraManglish (**10/10**) and 70 to the live Qwen3-0.6B
model → **32/80 = 40.0%**; 79/80 offline; one UI timeout (`hmcmp-07`).

This is below the 50.0% composite estimate for the same set: the model's own
answers vary run to run (Manglish comprehension 3/10 here vs 6/10 earlier;
instruction following 1/5 vs 3/5). The composite numbers remain estimates; the
fresh routed runs are the end-to-end evidence.
