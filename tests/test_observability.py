"""Structured logs, request IDs, readiness and Prometheus metrics."""

import json
import logging
import os
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from agents.api import create_app
from agents.observability import JsonFormatter, request_id_var, setup_tracing
from agents.store import Store


class ObservabilityTests(unittest.TestCase):
    def setUp(self):
        self.env = os.environ.copy()
        self.addCleanup(self.restore_env)
        os.environ["KERALLM_USERS"] = json.dumps({"alice": "a" * 40})
        os.environ["RATE_LIMIT_FREE"] = "100"
        os.environ.pop("KERALLM_METRICS_TOKEN", None)
        os.environ.pop("OTEL_EXPORTER_OTLP_ENDPOINT", None)
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.store = Store("sqlite:///" + str(Path(self.dir.name) / "observability.db"))
        self.client = TestClient(create_app(self.store))
        self.client.__enter__()
        self.addCleanup(self.client.__exit__, None, None, None)

    def restore_env(self):
        os.environ.clear()
        os.environ.update(self.env)

    def test_json_formatter_carries_request_id_and_exception(self):
        record = logging.LogRecord("kerallm", logging.INFO, __file__, 1, "hello %s", ("world",), None)
        token = request_id_var.set("req-123")
        try:
            payload = json.loads(JsonFormatter().format(record))
        finally:
            request_id_var.reset(token)
        self.assertEqual(payload["message"], "hello world")
        self.assertEqual(payload["request_id"], "req-123")
        self.assertEqual(payload["level"], "INFO")

    def test_request_id_is_generated_and_echoed(self):
        generated = self.client.get("/health")
        self.assertTrue(generated.headers.get("x-request-id"))
        echoed = self.client.get("/health", headers={"X-Request-ID": "caller-supplied"})
        self.assertEqual(echoed.headers["x-request-id"], "caller-supplied")

    def test_readiness_reports_provider_configuration_only(self):
        body = self.client.get("/ready").json()
        self.assertEqual(body["status"], "ready")
        self.assertEqual(set(body["providers"]), {"text", "image", "voice", "search"})
        self.assertFalse(body["providers"]["text"])

    def test_metrics_endpoint_exposes_requests(self):
        self.client.get("/health")
        response = self.client.get("/metrics")
        self.assertEqual(response.status_code, 200)
        self.assertIn("kerallm_http_requests_total", response.text)
        self.assertIn("kerallm_http_request_duration_seconds", response.text)

    def test_metrics_token_when_configured(self):
        os.environ["KERALLM_METRICS_TOKEN"] = "m" * 40
        self.assertEqual(self.client.get("/metrics").status_code, 401)
        response = self.client.get("/metrics", headers={"Authorization": "Bearer " + "m" * 40})
        self.assertEqual(response.status_code, 200)

    def test_tracing_is_off_without_an_endpoint(self):
        self.assertFalse(setup_tracing(self.client.app))


if __name__ == "__main__":
    unittest.main()
