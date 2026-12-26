# Gateway API

FastAPI exposes OpenAPI JSON at /openapi.json and interactive docs at /docs.
Every operation except /health, /ready and documentation requires Authorization:
Bearer <operator-issued-token or OIDC/JWT access token>. Invalid tokens return 401; quotas return 429;
unconfigured providers return 503; upstream/tool failures return 502 or a
stream error event. Web frontend proxies these paths with /api prefix.

| Method | Path | Body or purpose |
|---|---|---|
| GET | /health | Gateway DB liveness |
| GET | /ready | DB check plus configured (not live-probed) providers |
| GET | /metrics | Prometheus text metrics; optional KERALLM_METRICS_TOKEN bearer |
| GET | /capabilities | Configured, not live-verified, features |
| POST/GET | /sessions | Create with title / list owned |
| GET/DELETE | /sessions/{uuid} | Read messages or delete owned session |
| POST | /chat | session_id UUID, prompt; NDJSON stream |
| POST | /feedback | message_id, rating -1/1, category, note |
| POST | /image | prompt; PNG asset reference |
| POST | /speech | prompt; WAV asset reference |
| POST | /video | prompt; 202 queued job reference |
| POST | /voice | multipart file; transcript, answer, WAV reference |
| GET | /media/{uuid} | Owned asset state |
| GET | /media/{uuid}/content | Authenticated PNG/WAV/MP4 |

Every response carries an X-Request-ID header (the caller's value is echoed).
The kerallm logger writes one JSON object per line with that request ID.
Chat NDJSON events: token ({text}), tool ({name,result}), done ({message_id}),
or error ({message}). A successful done identifies the stored assistant
message. A connection closing without done is incomplete.

MCP configuration for a local client (set actual token privately):
```json
{"mcpServers":{"kerallm":{"command":"python","args":["-m","agents.mcp.server"],"env":{"KERALLM_API_URL":"http://127.0.0.1:8080","KERALLM_TOKEN":"REPLACE_WITH_PRIVATE_TOKEN"}}}}
```
Requires the installed package or repository on PYTHONPATH. Use a separate
least-privilege token per client. MCP tools: generate_image, generate_video,
generate_speech, media_status, list_sessions. The client returns actual gateway
results and errors, never substituted media.

## KeraLab (authenticated)

The Next.js `/lab` workspace uses the existing same-origin allowlisted gateway proxy
(`/api/lab/...`); the FastAPI routes below require the configured bearer token.
Private records are visible only to their owner. Dataset upload requires an
explicit rights assertion; it is not an independent license or consent check.

| Method | Route | Purpose |
|---|---|---|
| GET/POST | /lab/datasets | List own metadata / upload JSON object rows, title, source, license, rights_confirmed |
| GET/DELETE | /lab/datasets/{uuid} | Read own rows and digest / delete private record and detach notebooks |
| GET/POST | /lab/notebooks | List own notebooks / create title, cells, optional dataset_id |
| GET/POST/DELETE | /lab/notebooks/{uuid} | Read, save with version (409 on stale version), delete own notebook |
| GET/POST | /lab/competitions | List published challenges / explicitly publish non-label input fields, specify dataset_id and label |
| GET | /lab/competitions/{uuid} | Public-to-authenticated inputs and actual aggregate leaderboard, never secret labels |
| POST | /lab/competitions/{uuid}/submit | JSON predictions array, display_name, publish_confirmed; one final entry per non-host account |
| POST | /lab/competitions/{uuid}/close | Host closes submissions |
| DELETE | /lab/competitions/{uuid} | Host deletes challenge and leaderboard |

Limits: 5 MiB canonical JSON per record, 50,000 dataset rows, 50 code cells with
50,000 characters each, at most 20 datasets / 100 notebooks / 10 competitions
per account. Challenges contain 2–1,000 rows with string labels; exact matching
is case- and whitespace-sensitive; result = correct / total. No hidden provider
calls. The challenge copies data independently of the source; deleting a private
dataset does not recall published challenge inputs. Delete the challenge separately.
An authenticated participant chooses a display name and explicitly consents to
publishing the score; no individual predictions are stored. The host must check
all non-label fields for label leakage and publication rights. This is not a
closed-data competition sandbox or identity certification.

### Authenticated community routes

- GET/POST `/lab/community/discussions` — list shared threads, create with title, body, display_name and publish_confirmed.
- GET/POST `/lab/community/models` — list/publish model metadata, same fields plus artifact_url (HTTPS, no credentials/query/fragment), revision and license. No fetch or artifact verification.
- GET/DELETE `/lab/community/{discussions|models}/{uuid}` — read shared record with replies/counts or owner-delete (cascades).
- POST `/lab/community/{kind}/{uuid}/vote` — set `active: true|false`; unique per account, no self-vote.
- POST `/lab/community/{kind}/{uuid}/replies` — body, display_name, publish_confirmed.
- DELETE `/lab/community/{kind}/{uuid}/replies/{reply_uuid}` — reply-author delete.

All are bearer-authenticated and share only explicitly published content with
other authenticated accounts. Limits: 25 posts per account per category, 200
replies and 500 active votes per account. Newest 100 posts/replies are shown.
Display names, artifact links and license assertions are unverified metadata.
No model scores or credentials are accepted through the card schema.
