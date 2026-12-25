"""Structured JSON logs, request IDs and Prometheus metrics for the gateway.

``configure_logging()`` makes the ``kerallm`` logger emit one JSON object per
line with the active request ID. ``observe_request`` is an HTTP middleware
that assigns the ID, records counters/latency and adds ``X-Request-ID`` to the
response. ``setup_tracing`` enables OpenTelemetry only when
``OTEL_EXPORTER_OTLP_ENDPOINT`` is set and the optional ``observability``
extra is installed.
"""

import hmac
import json
import logging
import os
import time
import uuid
from contextvars import ContextVar

from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

request_id_var = ContextVar("kerallm_request_id", default="-")

REQUEST_COUNT = Counter(
    "kerallm_http_requests_total",
    "Gateway HTTP requests by method, route and status",
    ["method", "route", "status"],
)
REQUEST_DURATION = Histogram(
    "kerallm_http_request_duration_seconds",
    "Gateway HTTP request duration in seconds",
    ["method", "route"],
)


class JsonFormatter(logging.Formatter):
    def format(self, record):
        payload = {
            "ts": time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(record.created))
            + f".{int(record.msecs):03d}Z",
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "request_id": request_id_var.get(),
        }
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=False)


def configure_logging():
    """Attach one JSON handler to the ``kerallm`` logger (idempotent)."""
    logger = logging.getLogger("kerallm")
    if getattr(logger, "_kerallm_json", False):
        return logger
    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter())
    logger.handlers[:] = [handler]
    logger.setLevel(os.getenv("KERALLM_LOG_LEVEL", "INFO").upper())
    logger.propagate = False
    logger._kerallm_json = True
    return logger


async def observe_request(request, call_next):
    """HTTP middleware: request ID, access log line and Prometheus observation."""
    rid = (request.headers.get("x-request-id") or uuid.uuid4().hex)[:128]
    token = request_id_var.set(rid)
    started = time.perf_counter()
    status = 500
    try:
        response = await call_next(request)
        status = response.status_code
    finally:
        duration = time.perf_counter() - started
        route = getattr(request.scope.get("route"), "path", None) or "unmatched"
        REQUEST_COUNT.labels(request.method, route, str(status)).inc()
        REQUEST_DURATION.labels(request.method, route).observe(duration)
        logging.getLogger("kerallm.access").info(
            "%s %s %s %.4f", request.method, route, status, duration
        )
        request_id_var.reset(token)
    response.headers["X-Request-ID"] = rid
    return response


def metrics_payload():
    return generate_latest(), CONTENT_TYPE_LATEST


def metrics_authorized(authorization):
    """True when no metrics token is configured, or the bearer token matches."""
    expected = os.getenv("KERALLM_METRICS_TOKEN", "").strip()
    if not expected:
        return True
    token = authorization.removeprefix("Bearer ") if authorization.startswith("Bearer ") else ""
    return bool(token) and hmac.compare_digest(token.encode(), expected.encode())


def setup_tracing(app):
    """Enable OpenTelemetry tracing when an OTLP endpoint and the extra are present."""
    endpoint = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "").strip()
    if not endpoint:
        return False
    try:
        from opentelemetry import trace
        from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
        from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
        from opentelemetry.sdk.resources import Resource
        from opentelemetry.sdk.trace import TracerProvider
        from opentelemetry.sdk.trace.export import BatchSpanProcessor
    except ImportError:
        logging.getLogger("kerallm").warning(
            "OTEL_EXPORTER_OTLP_ENDPOINT is set but the observability extra is not installed; tracing disabled"
        )
        return False
    provider = TracerProvider(
        resource=Resource.create({"service.name": os.getenv("OTEL_SERVICE_NAME", "kerallm-gateway")})
    )
    provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter(endpoint=endpoint)))
    trace.set_tracer_provider(provider)
    FastAPIInstrumentor.instrument_app(app)
    return True
