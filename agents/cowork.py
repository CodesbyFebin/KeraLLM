"""Consent-gated clients for real Sarvam and operator-managed HTTPS connectors."""
import base64
import binascii
import ipaddress
import json
import os
import re
from urllib.parse import urlsplit
from typing import Literal

import httpx
from fastapi import Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, Field

SARVAM = "https://api.sarvam.ai"
LIMIT = 12 * 1024 * 1024
NAME = re.compile(r"^[a-z][a-z0-9-]{0,47}$")


class TextRequest(BaseModel):
    text: str = Field(min_length=1, max_length=12000)


class VoiceRequest(BaseModel):
    text: str = Field(min_length=1, max_length=1800)
    language: Literal["ml-IN", "en-IN", "hi-IN", "ta-IN", "kn-IN", "te-IN", "bn-IN", "mr-IN", "gu-IN", "pa-IN", "od-IN"] = "ml-IN"
    speaker: Literal["shubh", "neha", "priya", "ratan", "ishita", "ritu", "rohan"] = "shubh"
    pace: float = Field(default=1.0, ge=0.5, le=2.0)
    pitch: float = Field(default=0.0, ge=-0.5, le=0.5)


SpeechMode = Literal["transcribe", "translate", "verbatim", "translit", "codemix"]
SpeechLanguage = Literal["ml-IN", "en-IN", "hi-IN", "ta-IN", "kn-IN", "te-IN", "bn-IN", "mr-IN", "gu-IN", "pa-IN", "od-IN"]


class ConnectorRequest(BaseModel):
    name: str = Field(pattern=NAME.pattern)
    payload: dict = Field(default_factory=dict)


def connectors():
    """Only deployment administrators supply destinations and credential env names."""
    try:
        rows = json.loads(os.getenv("COWORK_CONNECTORS_JSON", "{}"))
        if not isinstance(rows, dict) or len(rows) > 32:
            raise ValueError()
        result = {}
        for name, descriptor in rows.items():
            if not NAME.fullmatch(name) or not isinstance(descriptor, dict):
                raise ValueError()
            url = urlsplit(descriptor["url"])
            host = url.hostname or ""
            if (url.scheme != "https" or not host or "." not in host
                    or host.lower().endswith((".local", ".internal", ".localhost"))
                    or url.username or url.password or url.fragment or url.port not in (None, 443)):
                raise ValueError()
            try:
                ipaddress.ip_address(host)
            except ValueError:
                pass
            else:
                raise ValueError()
            method = descriptor.get("method", "GET")
            secret_env = descriptor.get("bearer_env")
            if method not in ("GET", "POST") or (secret_env and not re.fullmatch(r"[A-Z][A-Z0-9_]*", secret_env)):
                raise ValueError()
            if secret_env and not os.getenv(secret_env):
                continue
            result[name] = (descriptor["url"], method, secret_env)
        return result
    except (ValueError, KeyError, TypeError, AttributeError):
        raise HTTPException(503, "Invalid operator connector configuration") from None


async def request_json(url, method="POST", limit=LIMIT, **kwargs):
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(60, connect=10), follow_redirects=False,
                                     trust_env=False) as client:
            async with client.stream(method, url, **kwargs) as response:
                if not 200 <= response.status_code < 300:
                    raise HTTPException(502, f"Upstream HTTP {response.status_code}")
                data = bytearray()
                async for part in response.aiter_bytes():
                    if len(data) + len(part) > limit:
                        raise HTTPException(502, "Upstream response exceeded limit")
                    data.extend(part)
        return json.loads(data)
    except (httpx.HTTPError, ValueError, UnicodeError):
        raise HTTPException(502, "Upstream request or JSON response failed") from None


def sarvam_headers():
    key = os.getenv("SARVAM_API_KEY")
    if not key:
        raise HTTPException(503, "Sarvam API key is not configured")
    return {"api-subscription-key": key}


async def sarvam_chat(text):
    model = os.getenv("SARVAM_CHAT_MODEL", "sarvam-105b-conversations")
    result = await request_json(SARVAM + "/v2/chat/completions", headers=sarvam_headers(), json={
        "model": model, "messages": [{"role": "user", "content": text}],
        "max_tokens": 512, "stream": False,
    })
    try:
        answer = result["choices"][0]["message"]["content"]
        if not isinstance(answer, str) or not answer.strip():
            raise ValueError()
        usage = result.get("usage") or {}
        return {"text": answer, "model": model, "usage": {
            key: usage[key] for key in ("prompt_tokens", "completion_tokens", "total_tokens")
            if type(usage.get(key)) is int and usage[key] >= 0
        }}
    except (KeyError, IndexError, TypeError, ValueError, AttributeError):
        raise HTTPException(502, "Sarvam returned no usable completion") from None


async def sarvam_speech(text, language="ml-IN", speaker="shubh", pace=1.0, pitch=0.0):
    result = await request_json(SARVAM + "/text-to-speech", headers=sarvam_headers(), json={
        "text": text, "language_code": language, "model": "bulbul:v3", "speaker": speaker,
        "pace": pace, "pitch": pitch, "output_audio_codec": "wav",
    })
    try:
        audio = result["audios"][0]
        decoded = base64.b64decode(audio, validate=True)
        if len(decoded) < 44 or decoded[:4] != b"RIFF" or decoded[8:12] != b"WAVE":
            raise ValueError()
        return {"audio": audio, "mime": "audio/wav", "model": "bulbul:v3", "speaker": speaker, "language": language}
    except (KeyError, TypeError, IndexError, ValueError, binascii.Error):
        raise HTTPException(502, "Sarvam returned no valid WAV audio") from None


async def sarvam_transcribe(file, mode="transcribe", language="ml-IN"):
    headers = sarvam_headers()
    audio = await file.read(LIMIT + 1)
    if not audio or len(audio) > LIMIT:
        raise HTTPException(413, "Audio must be nonempty and at most 12 MiB")
    if not (file.content_type or "").startswith("audio/") and file.content_type not in (
        "video/webm", "video/mp4", "application/octet-stream"
    ):
        raise HTTPException(415, "Expected an audio recording")
    result = await request_json(SARVAM + "/speech-to-text", headers=headers, files={
        "file": ("recording" + os.path.splitext(file.filename or "")[1][:10], audio, file.content_type)
    }, data={"model": "saaras:v4", "language_code": language, "mode": mode})
    text = result.get("transcript") if isinstance(result, dict) else None
    if not isinstance(text, str) or not text.strip():
        raise HTTPException(502, "Sarvam returned no transcript")
    return {"text": text, "model": "saaras:v4", "mode": mode,
            "language_code": result.get("language_code", language),
            "request_id": result.get("request_id")}


def register_cowork(app, owner):
    @app.get("/cowork/connectors")
    def list_connectors(user=Depends(owner)):
        return {"sarvam_configured": bool(os.getenv("SARVAM_API_KEY")),
                "custom": [{"name": name, "method": spec[1]} for name, spec in connectors().items()],
                "scope": "configuration only; not a live provider check"}

    @app.post("/cowork/custom")
    async def custom(body: ConnectorRequest, user=Depends(owner)):
        spec = connectors().get(body.name)
        if not spec:
            raise HTTPException(404, "Connector not configured")
        url, method, secret_env = spec
        if method == "GET" and body.payload:
            raise HTTPException(422, "GET connectors do not accept payloads")
        if len(json.dumps(body.payload).encode()) > 32 * 1024:
            raise HTTPException(413, "Connector payload too large")
        headers = {"Authorization": "Bearer " + os.environ[secret_env]} if secret_env else {}
        kwargs = {"json": body.payload} if method == "POST" else {}
        return {"data": await request_json(url, method=method, limit=1024 * 1024, headers=headers, **kwargs)}

    @app.post("/cowork/sarvam/chat")
    async def chat(body: TextRequest, user=Depends(owner)):
        return await sarvam_chat(body.text)

    @app.post("/cowork/sarvam/speech")
    async def speech(body: VoiceRequest, user=Depends(owner)):
        return await sarvam_speech(body.text, body.language, body.speaker, body.pace, body.pitch)

    @app.post("/cowork/sarvam/transcribe")
    async def transcribe(file: UploadFile = File(...), mode: SpeechMode = Form("transcribe"),
                         language: SpeechLanguage = Form("ml-IN"), user=Depends(owner)):
        return await sarvam_transcribe(file, mode, language)

    @app.post("/cowork/sarvam/voice")
    async def voice(file: UploadFile = File(...), user=Depends(owner)):
        transcript = (await sarvam_transcribe(file))["text"]
        answer = await sarvam_chat("Reply briefly in Malayalam to this voice message:\n" + transcript)
        # Bound the speech request, never silently truncate or synthesize fabricated text.
        if len(answer["text"]) > 1800:
            raise HTTPException(502, "Voice reply exceeded speech limit; use chat for long replies")
        return {"transcript": transcript, **answer, **{"speech": await sarvam_speech(answer["text"])}}
