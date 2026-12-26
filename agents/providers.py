"""Provider adapters for OpenAI-compatible vLLM, media, STT and search."""

import base64
import json
import os
from pathlib import Path
import httpx
from agents.config import provider, SYSTEM
from agents.context import trim_conversation

MAX_MEDIA = 100 * 1024 * 1024


class ProviderUnavailable(RuntimeError):
    pass


def require(name, *, model=True):
    p = provider(name)
    if not p.url or (model and not p.model):
        raise ProviderUnavailable(f"{name} provider not configured")
    return p


async def complete(messages, *, max_tokens=512):
    p = require("VLLM")
    async with httpx.AsyncClient(trust_env=False, timeout=120) as c:
        r = await c.post(
            p.url + "/chat/completions",
            headers=p.headers,
            json={
                "model": p.model,
                "messages": [{"role": "system", "content": SYSTEM}, *messages],
                "max_tokens": max_tokens,
                "stream": False,
            },
        )
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"]


async def stream_chat(messages, tools, execute, max_tokens=1024, context_tokens=8192):
    """Stream genuine tokens; aggregate tool-call fragments, execute server-owned tools.

    The context budget is recalculated before every request, so tool results and
    tool schemas cannot push the conversation past the model's window.
    """
    p = require("VLLM")
    history = [{"role": "system", "content": SYSTEM}, *messages]
    async with httpx.AsyncClient(trust_env=False, timeout=httpx.Timeout(120, connect=10)) as c:
        for step in range(5):
            use_tools = tools if tools and step < 4 else None
            body = {
                "model": p.model,
                "messages": trim_conversation(history, context_tokens=context_tokens, output_tokens=max_tokens, tools=use_tools),
                "max_tokens": max_tokens,
                "stream": True,
            }
            if use_tools:
                body["tools"] = use_tools
                body["tool_choice"] = "auto"
            calls = {}
            words = []
            finished = False
            async with c.stream("POST", p.url + "/chat/completions", headers=p.headers, json=body) as r:
                r.raise_for_status()
                async for line in r.aiter_lines():
                    if not line.startswith("data:"):
                        continue
                    payload = line[5:].strip()
                    if payload == "[DONE]":
                        finished = True
                        break
                    choices = json.loads(payload).get("choices", [])
                    if not choices:
                        continue
                    delta = choices[0].get("delta", {})
                    if delta.get("content"):
                        words.append(delta["content"])
                        yield {"type": "token", "text": delta["content"]}
                    for fragment in delta.get("tool_calls") or []:
                        idx = fragment["index"]
                        call = calls.setdefault(
                            idx, {"id": "", "type": "function", "function": {"name": "", "arguments": ""}}
                        )
                        call["id"] += fragment.get("id") or ""
                        fn = fragment.get("function") or {}
                        call["function"]["name"] += fn.get("name") or ""
                        call["function"]["arguments"] += fn.get("arguments") or ""
            if not finished:
                raise ProviderUnavailable("Text stream ended before completion")
            if not calls:
                return
            history.append(
                {"role": "assistant", "content": "".join(words) or None, "tool_calls": list(calls.values())}
            )
            for call in calls.values():
                name = call["function"]["name"]
                if not call["id"]:
                    raise ProviderUnavailable("Provider returned invalid tool call")
                try:
                    result = await execute(name, json.loads(call["function"]["arguments"]))
                except Exception:
                    result = {"error": "Tool failed; no result was produced"}
                yield {"type": "tool", "name": name, "result": result}
                history.append(
                    {
                        "role": "tool",
                        "tool_call_id": call["id"],
                        "content": json.dumps(result, ensure_ascii=False),
                    }
                )
        raise ProviderUnavailable("Tool round limit exceeded")


async def media_bytes(name, suffix, body):
    p = require(name)
    async with httpx.AsyncClient(trust_env=False, timeout=httpx.Timeout(300, connect=10)) as c:
        async with c.stream("POST", p.url + suffix, headers=p.headers, json={"model": p.model, **body}) as r:
            r.raise_for_status()
            data = bytearray()
            async for chunk in r.aiter_bytes():
                data.extend(chunk)
                if len(data) > MAX_MEDIA:
                    raise ProviderUnavailable("Media too large")
            content_type = r.headers.get("content-type", "").split(";")[0]
            if content_type == "application/json" and name == "FLUX":
                data = base64.b64decode(json.loads(data)["data"][0]["b64_json"], validate=True)
                content_type = "image/png"
            if name == "FLUX" and (content_type != "image/png" or not data.startswith(b"\x89PNG\r\n\x1a\n")):
                raise ProviderUnavailable("Image provider did not return PNG")
            if name == "TTS" and (
                content_type not in {"audio/wav", "audio/x-wav"} or not data.startswith(b"RIFF")
            ):
                raise ProviderUnavailable("Speech provider did not return WAV")
            return bytes(data)


async def transcribe(audio, mime):
    p = require("STT")
    async with httpx.AsyncClient(trust_env=False, timeout=120) as c:
        r = await c.post(
            p.url + "/audio/transcriptions",
            headers=p.headers,
            files={"file": ("recording", audio, mime)},
            data={"model": p.model, "language": "ml"},
        )
        r.raise_for_status()
        return r.json()["text"]


async def search(query):
    """SearXNG JSON search API, operator supplied instance; no scraped or invented results."""
    p = require("SEARCH", model=False)
    async with httpx.AsyncClient(trust_env=False, timeout=20) as c:
        r = await c.get(p.url + "/search", headers=p.headers, params={"q": query, "format": "json"})
        r.raise_for_status()
        return [
            {"title": x.get("title"), "url": x.get("url"), "snippet": x.get("content")}
            for x in r.json()["results"][:5]
        ]


def storage_path(mid, suffix):
    root = Path(os.getenv("MEDIA_ROOT", "./data/media")).resolve()
    root.mkdir(parents=True, exist_ok=True)
    return root / (mid + suffix)


def save_bytes(mid, suffix, data):
    path = storage_path(mid, suffix)
    temp = path.with_suffix(path.suffix + ".partial")
    temp.write_bytes(data)
    temp.replace(path)
    return str(path)
