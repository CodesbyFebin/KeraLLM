import json
import os
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from agents.api import create_app
from agents.store import Store


class CoworkTest(unittest.TestCase):
    def setUp(self):
        original = os.environ.copy()
        self.addCleanup(lambda: (os.environ.clear(), os.environ.update(original)))
        os.environ["KERALLM_USERS"] = json.dumps({"cowork-test": "c" * 40})
        os.environ["RATE_LIMIT_FREE"] = "100"
        os.environ.pop("SARVAM_API_KEY", None)
        os.environ.pop("COWORK_CONNECTORS_JSON", None)
        os.environ.pop("REDIS_URL", None)
        self.auth = {"Authorization": "Bearer " + "c" * 40}
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.client = TestClient(create_app(Store("sqlite:///" + str(Path(tmp.name) / "cowork.db"))))
        self.client.__enter__()
        self.addCleanup(self.client.__exit__, None, None, None)

    def test_no_key_and_auth_fail_closed(self):
        self.assertEqual(self.client.get("/cowork/connectors").status_code, 401)
        self.assertFalse(self.client.get("/cowork/connectors", headers=self.auth).json()["sarvam_configured"])
        for path in ("chat", "speech"):
            self.assertEqual(self.client.post("/cowork/sarvam/" + path, json={"text": "മലയാളം"}).status_code, 401)
            self.assertEqual(self.client.post("/cowork/sarvam/" + path, headers=self.auth,
                                             json={"text": "മലയാളം"}).status_code, 503)
        for path in ("voice", "transcribe"):
            self.assertEqual(self.client.post("/cowork/sarvam/" + path, headers=self.auth,
                                             files={"file": ("voice.wav", b"test", "audio/wav")}).status_code, 503)

    def test_payload_and_operator_allowlist(self):
        self.assertEqual(self.client.post("/cowork/custom", headers=self.auth,
                                         json={"name": "unknown", "payload": {}}).status_code, 404)
        for url in ("http://example.org", "https://127.0.0.1", "https://secrets.internal",
                    "https://admin:pass@example.org", "https://example.org:8443"):
            os.environ["COWORK_CONNECTORS_JSON"] = json.dumps({"data": {"url": url}})
            self.assertEqual(self.client.get("/cowork/connectors", headers=self.auth).status_code, 503)
        os.environ["COWORK_CONNECTORS_JSON"] = json.dumps({
            "data": {"url": "https://example.org/data", "method": "GET"},
            "private": {"url": "https://example.org/api", "bearer_env": "COWORK_TEST_KEY"},
        })
        os.environ.pop("COWORK_TEST_KEY", None)
        self.assertEqual(self.client.get("/cowork/connectors", headers=self.auth).json()["custom"],
                         [{"name": "data", "method": "GET"}])
        self.assertEqual(self.client.post("/cowork/custom", headers=self.auth,
                                         json={"name": "data", "payload": {"url":"https://evil.example"}}).status_code, 422)
        self.assertEqual(self.client.post("/cowork/custom", headers=self.auth,
                                         json={"name": "https://evil.example"}).status_code, 422)
        self.assertEqual(self.client.post("/cowork/sarvam/chat", headers=self.auth,
                                         json={"text": ""}).status_code, 422)
