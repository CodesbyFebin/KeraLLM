# Gateway API

FastAPI exposes OpenAPI JSON at /openapi.json and interactive docs at /docs.
Every operation except /health and documentation requires Authorization:
Bearer <operator-issued-token>. Invalid tokens return 401; quotas return 429;
unconfigured providers return 503; upstream/tool failures return 502 or a
stream error event. Web frontend proxies these paths with /api prefix.

| Method | Path | Body or purpose |
|---|---|---|
| GET | /health | Gateway DB liveness |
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
