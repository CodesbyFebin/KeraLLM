"""Provider adapter tests against a local HTTP server (no external network)."""

import asyncio
import json
import os
import threading
import unittest
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from agents.providers import ProviderUnavailable, complete, media_bytes, require, save_bytes, search, storage_path, stream_chat, transcribe


def sse(obj):
    return "data: " + json.dumps(obj)


class Handler(BaseHTTPRequestHandler):
    script = []
    bodies = []
    paths = []
    get_json = {"results": [{"title": "Kerala", "url": "https://example.org", "content": "snippet"}]}

    def log_message(self, *args):
        pass

    def _send(self, data, content_type):
        self.send_response(200)
        self.send_header("content-type", content_type)
        self.send_header("content-length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        Handler.paths.append(self.path)
        self._send(json.dumps(Handler.get_json).encode(), "application/json")

    def do_POST(self):
        Handler.paths.append(self.path)
        length = int(self.headers.get("content-length", 0))
        raw = self.rfile.read(length)
        try:
            body = json.loads(raw or b"{}")
        except ValueError:
            body = {"_raw": raw[:200].decode("utf-8", "replace")}
        Handler.bodies.append(body)
        step = Handler.script.pop(0)
        if "json" in step:
            self._send(json.dumps(step["json"]).encode(), "application/json")
            return
        if "bytes" in step:
            self._send(step["bytes"], step.get("content_type", "application/octet-stream"))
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
        Handler.paths = []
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

    def test_media_bytes_returns_png_and_wav(self):
        png = b"\x89PNG\r\n\x1a\n" + b"0" * 16
        wav = b"RIFF" + b"0" * 32
        os.environ["FLUX_BASE_URL"] = self.base
        os.environ["FLUX_MODEL_NAME"] = "flux"
        os.environ["TTS_BASE_URL"] = self.base
        os.environ["TTS_MODEL_NAME"] = "tts"
        Handler.script = [{"bytes": png, "content_type": "image/png"}]
        self.assertEqual(asyncio.run(media_bytes("FLUX", "/images/generations", {"prompt": "x"})), png)
        Handler.script = [{"bytes": wav, "content_type": "audio/wav"}]
        self.assertEqual(asyncio.run(media_bytes("TTS", "/audio/speech", {"input": "x"})), wav)

    def test_media_bytes_accepts_base64_json_images_and_rejects_wrong_types(self):
        import base64

        png = b"\x89PNG\r\n\x1a\n" + b"0" * 16
        os.environ["FLUX_BASE_URL"] = self.base
        os.environ["FLUX_MODEL_NAME"] = "flux"
        os.environ["TTS_BASE_URL"] = self.base
        os.environ["TTS_MODEL_NAME"] = "tts"
        Handler.script = [{"json": {"data": [{"b64_json": base64.b64encode(png).decode()}]}}]
        self.assertEqual(asyncio.run(media_bytes("FLUX", "/images/generations", {})), png)
        Handler.script = [{"bytes": b"<html>", "content_type": "text/html"}]
        with self.assertRaises(ProviderUnavailable):
            asyncio.run(media_bytes("FLUX", "/images/generations", {}))
        Handler.script = [{"json": {"nope": 1}}]
        with self.assertRaises(ProviderUnavailable):
            asyncio.run(media_bytes("TTS", "/audio/speech", {}))

    def test_transcribe_and_search(self):
        os.environ["STT_BASE_URL"] = self.base
        os.environ["STT_MODEL_NAME"] = "stt"
        os.environ["SEARCH_BASE_URL"] = self.base
        os.environ.pop("SEARCH_MODEL_NAME", None)
        Handler.script = [{"json": {"text": "നമസ്കാരം"}}]
        self.assertEqual(asyncio.run(transcribe(b"RIFF", "audio/wav")), "നമസ്കാരം")
        results = asyncio.run(search("kerala"))
        self.assertEqual(results, [{"title": "Kerala", "url": "https://example.org", "snippet": "snippet"}])
        self.assertIn("/search", Handler.paths[-1])
        with self.assertRaises(ProviderUnavailable):
            os.environ.pop("SEARCH_BASE_URL")
            asyncio.run(search("kerala"))

    def test_save_bytes_writes_the_file_atomically(self):
        import tempfile

        with tempfile.TemporaryDirectory() as root:
            os.environ["MEDIA_ROOT"] = root
            path = save_bytes("job-1", ".png", b"data")
            self.assertTrue(Path(path).exists())
            self.assertEqual(Path(path).read_bytes(), b"data")
            self.assertFalse(list(Path(root).glob("*.partial")))
            self.assertEqual(storage_path("job-2", ".wav").parent, Path(root).resolve())
            os.environ.pop("MEDIA_ROOT")


if __name__ == "__main__":
    unittest.main()
