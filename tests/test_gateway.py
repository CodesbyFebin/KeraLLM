import os
import tempfile
import unittest
from pathlib import Path
from fastapi.testclient import TestClient
from agents.api import create_app
from agents.store import Store

TOKEN = "a" * 40
OTHER = "b" * 40
AUTH = {"Authorization": f"Bearer {TOKEN}"}
ALT = {"Authorization": f"Bearer {OTHER}"}


class GatewayTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        # Isolated application configuration, not provider mocking.
        self.env = os.environ.copy()
        os.environ["KERALLM_USERS"] = '{"alice":"' + TOKEN + '","bob":"' + OTHER + '"}'
        for name in ("VLLM", "FLUX", "TTS", "STT", "SEARCH"):
            os.environ.pop(name + "_BASE_URL", None)
            os.environ.pop(name + "_MODEL_NAME", None)
        os.environ.pop("REDIS_URL", None)
        os.environ.pop("VIDEO_MODEL_PATH", None)
        os.environ["RATE_LIMIT_FREE"] = "100"
        self.addCleanup(self.restore_env)
        self.store = Store(
            os.environ.get("TEST_DATABASE_URL") or "sqlite:///" + str(Path(self.dir.name) / "test.db")
        )
        self.client = TestClient(create_app(self.store))
        self.client.__enter__()
        self.addCleanup(self.client.__exit__, None, None, None)
        # CI PostgreSQL service is ephemeral; clear only the test accounts.
        with self.store.connection() as c:
            self.store.run(c, "DELETE FROM sessions WHERE owner IN (?,?)", ("alice", "bob"))
            self.store.run(c, "DELETE FROM media WHERE owner IN (?,?)", ("alice", "bob"))
            self.store.run(c, "DELETE FROM limits WHERE owner IN (?,?)", ("alice", "bob"))

    def restore_env(self):
        os.environ.clear()
        os.environ.update(self.env)

    def create_session(self):
        r = self.client.post("/sessions", headers=AUTH, json={"title": "കേരളം"})
        self.assertEqual(r.status_code, 201)
        return r.json()["id"]

    def test_health_scope_and_auth(self):
        self.assertEqual(self.client.get("/health").json()["status"], "ok")
        self.assertEqual(self.client.get("/sessions").status_code, 401)
        self.assertEqual(self.client.get("/sessions", headers=AUTH).status_code, 200)
        self.assertFalse(self.client.get("/capabilities", headers=AUTH).json()["text"])

    def test_crud_owner_isolation_and_persistence(self):
        sid = self.create_session()
        self.assertEqual(self.client.get("/sessions", headers=ALT).json(), [])
        self.assertEqual(self.client.get("/sessions/" + sid, headers=ALT).status_code, 404)
        mid = self.store.add_exchange("alice", sid, "നമസ്കാരം", "സുഖം")
        rows = self.client.get("/sessions/" + sid, headers=AUTH).json()
        self.assertEqual([x["content"] for x in rows], ["നമസ്കാരം", "സുഖം"])
        self.assertEqual(Store(self.store.url).messages("alice", sid)[1]["id"], mid)
        feedback = {"message_id": mid, "rating": 1, "category": "Language", "note": "thanks"}
        self.assertEqual(self.client.post("/feedback", json=feedback, headers=ALT).status_code, 404)
        self.assertEqual(self.client.post("/feedback", json=feedback, headers=AUTH).status_code, 201)
        self.assertEqual(self.client.delete("/sessions/" + sid, headers=ALT).status_code, 404)
        self.assertEqual(self.client.delete("/sessions/" + sid, headers=AUTH).status_code, 200)
        self.assertIsNone(self.store.messages("alice", sid))

    def test_unconfigured_inference_fails_closed(self):
        sid = self.create_session()
        self.assertEqual(
            self.client.post("/chat", headers=AUTH, json={"session_id": sid, "prompt": "hello"}).status_code,
            503,
        )
        for path in ("image", "video", "speech"):
            self.assertEqual(
                self.client.post("/" + path, headers=AUTH, json={"prompt": "hello"}).status_code, 503
            )
        self.assertEqual(self.client.get("/sessions/" + sid, headers=AUTH).json(), [])

    def test_media_isolation(self):
        mid = self.store.new_media("alice", "video")
        self.assertEqual(self.client.get("/media/" + mid, headers=ALT).status_code, 404)
        self.assertEqual(self.client.get("/media/" + mid, headers=AUTH).json()["state"], "queued")
        self.assertEqual(self.client.get("/media/" + mid + "/content", headers=AUTH).status_code, 404)

    def test_validation_and_limit(self):
        self.assertEqual(self.client.post("/image", headers=AUTH, json={"prompt": ""}).status_code, 422)
        self.assertEqual(self.client.get("/sessions/not-a-uuid", headers=AUTH).status_code, 422)
        os.environ["RATE_LIMIT_FREE"] = "2"
        # Three calls within a fixed window exceed the quota.
        responses = [self.client.get("/sessions", headers=AUTH).status_code for _ in range(3)]
        self.assertIn(429, responses)


if __name__ == "__main__":
    unittest.main()
