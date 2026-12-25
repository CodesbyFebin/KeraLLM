"""Provider adapter tests against a local HTTP server (no external network)."""

import asyncio
import json
import os
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from agents.providers import ProviderUnavailable, complete, require, stream_chat


def sse(obj):
    return "data: " + json.dumps(obj)


class Handler(BaseHTTPRequestHandler):
    script = []
    bodies = []

    def log_message(self, *args):
        pass

    def do_POST(self):
        length = int(self.headers.get("content-length", 0))
        body = json.loads(self.rfile.read(length) or b"{}")
        Handler.bodies.append(body)
        step = Handler.script.pop(0)
        if "json" in step:
            data = json.dumps(step["json"]).encode()
            self.send_response(200)
            self.send_header("content-type", "application/json")
            self.send_header("content-length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
        self.send_response(200)
        self.send_header("content-type", "text/event-stream")
        self.end_headers()
        for line in step["stream"]:
            self.wfile.write(line.encode() + b"\n")
        self.wfile.flush()


class ProviderTests(unittest.TestCase):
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
        Handler.script = []
        Handler.bodies = []
        os.environ["VLLM_BASE_URL"] = self.base
        os.environ["VLLM_MODEL_NAME"] = "test-model"
        os.environ["VLLM_API_KEY"] = "test-key"

    def restore_env(self):
        os.environ.clear()
        os.environ.update(self.env)

    async def collect(self, messages, tools, execute):
        return [event async for event in stream_chat(messages, tools, execute)]

    def test_require_raises_when_unconfigured(self):
        os.environ.pop("VLLM_BASE_URL")
        with self.assertRaises(ProviderUnavailable):
            require("VLLM")
        os.environ["VLLM_BASE_URL"] = self.base
        os.environ.pop("VLLM_MODEL_NAME")
        with self.assertRaises(ProviderUnavailable):
            require("VLLM")

    def test_complete_posts_the_request_and_returns_content(self):
        Handler.script = [{"json": {"choices": [{"message": {"content": "നമസ്കാരം"}}]}}]
        out = asyncio.run(complete([{"role": "user", "content": "hi"}], max_tokens=64))
        self.assertEqual(out, "നമസ്കാരം")
        body = Handler.bodies[0]
        self.assertEqual(body["model"], "test-model")
        self.assertEqual(body["max_tokens"], 64)
        self.assertFalse(body["stream"])
        self.assertEqual(body["messages"][0]["role"], "system")

    def test_stream_chat_yields_tokens_and_uses_the_lower_output_cap(self):
        Handler.script = [{"stream": [
            sse({"choices": [{"delta": {"content": "കേരളം"}}]}),
            sse({"choices": [{"delta": {"content": "!"}}]}),
            "data: [DONE]",
        ]}]
        events = asyncio.run(self.collect([{"role": "user", "content": "hi"}], [], None))
        self.assertEqual([e["text"] for e in events if e["type"] == "token"], ["കേരളം", "!"])
        self.assertEqual(Handler.bodies[0]["max_tokens"], 1024)
        self.assertNotIn("tools", Handler.bodies[0])

    def test_stream_chat_executes_tool_calls_and_continues(self):
        call = {"choices": [{"delta": {"tool_calls": [{"index": 0, "id": "call-1", "function": {
            "name": "web_search", "arguments": json.dumps({"query": "kerala"})}}]}}]}
        Handler.script = [
            {"stream": [sse(call), "data: [DONE]"]},
            {"stream": [sse({"choices": [{"delta": {"content": "answer"}}]}), "data: [DONE]"]},
        ]
        seen = []

        async def execute(name, args):
            seen.append((name, args))
            return {"results": ["ok"]}

        tools = [{"type": "function", "function": {"name": "web_search"}}]
        events = asyncio.run(self.collect([{"role": "user", "content": "hi"}], tools, execute))
        self.assertEqual(seen, [("web_search", {"query": "kerala"})])
        self.assertEqual(events[0], {"type": "tool", "name": "web_search", "result": {"results": ["ok"]}})
        self.assertEqual(events[-1]["text"], "answer")
        self.assertEqual(Handler.bodies[0]["tool_choice"], "auto")
        self.assertEqual(Handler.bodies[1]["messages"][-1]["role"], "tool")

    def test_tool_failure_becomes_a_tool_error_not_a_crash(self):
        call = {"choices": [{"delta": {"tool_calls": [{"index": 0, "id": "c1", "function": {
            "name": "web_search", "arguments": "{}"}}]}}]}
        Handler.script = [
            {"stream": [sse(call), "data: [DONE]"]},
            {"stream": [sse({"choices": [{"delta": {"content": "sorry"}}]}), "data: [DONE]"]},
        ]

        async def execute(name, args):
            raise RuntimeError("boom")

        events = asyncio.run(self.collect([{"role": "user", "content": "hi"}], [{"type": "function"}], execute))
        self.assertEqual(events[0]["result"], {"error": "Tool failed; no result was produced"})
        self.assertEqual(events[-1]["text"], "sorry")


if __name__ == "__main__":
    unittest.main()
