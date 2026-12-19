"""Synchronous client for the existing KeraLLM gateway; no fallback responses."""
from urllib.parse import urlsplit
from uuid import UUID

import httpx


class KeraLLM:
    def __init__(self, base="http://127.0.0.1:8000", *, token):
        parsed = urlsplit(base)
        if (parsed.username or parsed.password or parsed.query or parsed.fragment or not parsed.hostname
                or not (parsed.scheme == "https" or parsed.scheme == "http" and parsed.hostname in {"localhost", "127.0.0.1", "::1"})):
            raise ValueError("Use HTTPS or an HTTP loopback gateway")
        if not isinstance(token, str) or not token.strip():
            raise ValueError("Bearer token required")
        self._client = httpx.Client(base_url=base.rstrip("/") + "/", headers={"Authorization": "Bearer " + token},
                                    timeout=120, follow_redirects=False, trust_env=False)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    def close(self):
        self._client.close()

    def _json(self, method, path, **kwargs):
        response = self._client.request(method, path, **kwargs)
        response.raise_for_status()
        return response.json()

    def health(self):
        # Unauthenticated health request: remove client default Authorization.
        request = self._client.build_request("GET", "health")
        request.headers.pop("Authorization", None)
        response = self._client.send(request)
        response.raise_for_status()
        return response.json()

    def capabilities(self):
        return self._json("GET", "capabilities")

    def create_session(self, title="New chat"):
        return self._json("POST", "sessions", json={"title": title})

    def sessions(self):
        return self._json("GET", "sessions")

    def messages(self, session_id):
        return self._json("GET", "sessions/" + str(UUID(str(session_id))))

    def delete_session(self, session_id):
        return self._json("DELETE", "sessions/" + str(UUID(str(session_id))))

    def chat(self, session_id, prompt):
        import json
        with self._client.stream("POST", "chat", json={"session_id": str(UUID(str(session_id))), "prompt": prompt}) as response:
            response.raise_for_status()
            for line in response.iter_lines():
                if not line.strip():
                    continue
                if len(line) > 4 * 1024 * 1024:
                    raise ValueError("NDJSON line limit exceeded")
                event = json.loads(line)
                if event["type"] == "error":
                    raise RuntimeError("KeraLLM inference failed")
                if event["type"] not in {"token", "tool", "done"}:
                    raise ValueError("Unknown gateway event")
                yield event
                if event["type"] == "done":
                    return
            raise RuntimeError("Gateway stream ended without completion")
