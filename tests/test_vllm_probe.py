"""Remote vLLM context-limit probe and the /capabilities/vllm endpoint."""

import json
import os
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from fastapi.testclient import TestClient

from agents.api import create_app
from agents.models import remote_context
from agents.store import Store

TOKEN = "d" * 40
AUTH = {"Authorization": f"Bearer {TOKEN}"}


class Handler(BaseHTTPRequestHandler):
    payload = {"data": [{"id": "Qwen3-0.6B", "max_model_len": 4096}]}

    def log_message(self, *args):
        pass

    def do_GET(self):
        data = json.dumps(Handler.payload).encode()
        self.send_response(200)
        self.send_header("content-type", "application/json")
        self.send_header("content-length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


class VllmProbeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.base = f"http://127.0.0.1:{cls.server.server_address[1]}/v1"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def setUp(self):
        self.env = os.environ.copy()
        self.addCleanup(self.restore_env)
        Handler.payload = {"data": [{"id": "Qwen3-0.6B", "max_model_len": 4096}]}

    def restore_env(self):
        os.environ.clear()
        os.environ.update(self.env)

    def test_remote_context_reads_max_model_len(self):
        self.assertEqual(remote_context(self.base), 4096)
        self.assertIsNone(remote_context("http://127.0.0.1:1/v1", timeout=0.5))
        Handler.payload = {"data": [{"id": "m"}]}
        self.assertIsNone(remote_context(self.base))
        self.assertIsNone(remote_context(""))

    def test_capabilities_vllm_reports_sync_state(self):
        os.environ["KERALLM_USERS"] = '{"alice":"' + TOKEN + '"}'
        os.environ["VLLM_BASE_URL"] = self.base
        os.environ["VLLM_MODEL_NAME"] = "Qwen3-0.6B"
        os.environ["VLLM_API_KEY"] = "k"
        os.environ["VLLM_MAX_MODEL_LEN"] = "8192"
        with tempfile.TemporaryDirectory() as d:
            client = TestClient(create_app(Store("sqlite:///" + str(Path(d) / "t.db"))))
            client.__enter__()
            self.addCleanup(client.__exit__, None, None, None)
            r = client.get("/capabilities/vllm", headers=AUTH).json()
            self.assertEqual(r["configured_context"], 8192)
            self.assertEqual(r["remote_max_model_len"], 4096)
            self.assertEqual(r["model"]["context"], 8192)  # min(registry 32768, server 8192)
            self.assertFalse(r["in_sync"])
            Handler.payload = {"data": [{"id": "Qwen3-0.6B", "max_model_len": 16384}]}
            os.environ["VLLM_MAX_MODEL_LEN"] = "16384"
            r = client.get("/capabilities/vllm", headers=AUTH).json()
            self.assertEqual(r["model"]["context"], 16384)
            self.assertTrue(r["in_sync"])
            os.environ.pop("VLLM_BASE_URL")
            self.assertEqual(client.get("/capabilities/vllm", headers=AUTH).status_code, 503)


if __name__ == "__main__":
    unittest.main()
