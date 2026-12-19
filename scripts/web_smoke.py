"""Test the production Next standalone build against a real FastAPI gateway."""

import os
import secrets
import socket
import subprocess
import tempfile
import time
from pathlib import Path
import httpx


def port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def main():
    with tempfile.TemporaryDirectory() as td:
        token = secrets.token_urlsafe(32)
        gateway, web = port(), port()
        env = {
            **os.environ,
            "DATABASE_URL": "sqlite:///" + str(Path(td) / "db.sqlite"),
            "KERALLM_USERS": '{"test":"' + token + '"}',
            "KERALLM_API_URL": f"http://127.0.0.1:{gateway}",
            "NEXT_TELEMETRY_DISABLED": "1",
            "HOSTNAME": "127.0.0.1",
            "PORT": str(web),
            "VLLM_BASE_URL": "",
            "VLLM_MODEL_NAME": "",
        }
        a = subprocess.Popen(["python", "-m", "uvicorn", "agents.api:app", "--port", str(gateway)], env=env)
        b = subprocess.Popen(["node", "apps/web/.next/standalone/apps/web/server.js"], env=env)
        try:
            with httpx.Client(trust_env=False, base_url=f"http://127.0.0.1:{web}", timeout=5) as c:
                for _ in range(100):
                    try:
                        if c.get("/").status_code == 200:
                            httpx.get(env["KERALLM_API_URL"] + "/health", trust_env=False).raise_for_status()
                            break
                    except httpx.HTTPError:
                        pass
                    if b.poll() is not None or a.poll() is not None:
                        raise RuntimeError("Server exited")
                    time.sleep(0.15)
                else:
                    raise RuntimeError("Servers not ready")
                for page in ["/", "/cloud", "/voice", "/settings"]:
                    r = c.get(page)
                    assert r.status_code == 200 and "KeraLLM" in r.text
                assert c.get("/api/sessions").status_code == 401
                headers = {"Authorization": "Bearer " + token}
                r = c.post("/api/sessions", json={"title": "മലയാളം"}, headers=headers)
                r.raise_for_status()
                sid = r.json()["id"]
                r = c.get("/api/sessions", headers=headers)
                r.raise_for_status()
                assert any(s["id"] == sid for s in r.json())
                assert (
                    c.post(
                        "/api/chat", json={"session_id": sid, "prompt": "hello"}, headers=headers
                    ).status_code
                    == 503
                )
                assert c.delete("/api/sessions/" + sid, headers=headers).status_code == 200
                print("PASS: production Next routes and authenticated real gateway CRUD")
        finally:
            b.terminate()
            a.terminate()
            b.wait(timeout=10)
            a.wait(timeout=10)


if __name__ == "__main__":
    main()
