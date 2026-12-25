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
