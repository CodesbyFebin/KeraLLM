"""KeraLLM HTTP API. Authentication, quotas, owner checks, and streaming."""

import json
import os
import logging
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal
from uuid import UUID

from fastapi import FastAPI, Depends, HTTPException, Header, Request, Response, UploadFile, File
from fastapi.responses import StreamingResponse, FileResponse
from starlette.concurrency import run_in_threadpool
from pydantic import BaseModel, Field
from agents.auth import resolve_user, validate_auth_config
from agents.config import provider
from agents.lab import init_lab, register_lab
from agents.cowork import register_cowork
from agents.document_ai import register_document_ai
from agents.community import init_community, register_community
from agents.observability import (
    configure_logging,
    metrics_authorized,
    metrics_payload,
    observe_request,
    setup_tracing,
)
from agents.context import trim_conversation
from agents.models import capabilities as model_capabilities, remote_context, server_context
from agents.providers import ProviderUnavailable, SYSTEM, stream_chat, complete, transcribe
from agents.store import Store
from agents.tools.schema import Prompt, definitions, dispatch

log = logging.getLogger("kerallm")


def create_app(store=None):
    db = store or Store()

    @asynccontextmanager
    async def lifespan(app):
        configure_logging()
        db.init()
        init_lab(db)
        init_community(db)
        validate_auth_config()
        setup_tracing(app)
        try:
            yield
        finally:
            await run_in_threadpool(db.close)

    app = FastAPI(title="KeraLLM", version="4.0.0", lifespan=lifespan)

    @app.middleware("http")
    async def request_context(request: Request, call_next):
        return await observe_request(request, call_next)

    def owner(authorization: str = Header(default="")):
        token = authorization.removeprefix("Bearer ")
        if not authorization.startswith("Bearer ") or len(token) > 1024:
            raise HTTPException(401, "Bearer token required")
        username = resolve_user(token)
        if username is not None:
            if not db.rate(username, int(os.getenv("RATE_LIMIT_FREE", "60"))):
                raise HTTPException(429, "Rate limit exceeded")
            return username
        raise HTTPException(401, "Invalid bearer token")

    @app.get("/health")
    def health():
        with db.connection() as c:
            db.run(c, "SELECT 1").fetchone()
        return {"status": "ok", "scope": "gateway and database only"}

    @app.get("/ready")
    def ready():
        with db.connection() as c:
            db.run(c, "SELECT 1").fetchone()
        return {
            "status": "ready",
            "scope": "gateway and database only",
            "providers": {
                "text": bool(provider("VLLM").url and provider("VLLM").model),
                "image": bool(provider("FLUX").url and provider("FLUX").model),
                "voice": all(provider(x).url and provider(x).model for x in ("VLLM", "STT", "TTS")),
                "search": bool(provider("SEARCH").url),
            },
        }

    @app.get("/metrics")
    def metrics(authorization: str = Header(default="")):
        if not metrics_authorized(authorization):
            raise HTTPException(401, "Metrics token required")
        payload, content_type = metrics_payload()
        return Response(payload, media_type=content_type)

    @app.get("/capabilities/vllm")
    def vllm_capabilities(user=Depends(owner)):
        p = provider("VLLM")
        if not p.url:
            raise HTTPException(503, "VLLM provider not configured")
        caps = model_capabilities(p.model)
        remote = remote_context(p.url, p.key)
        return {
            "configured_context": server_context(),
            "remote_max_model_len": remote,
            "model": caps,
            "in_sync": remote is None or remote >= caps["context"],
        }

    @app.get("/capabilities")
    def capabilities(user=Depends(owner)):
        return {
            "text": bool(provider("VLLM").url and provider("VLLM").model),
            "voice": all(provider(x).url and provider(x).model for x in ("VLLM", "STT", "TTS")),
            "tools": [x["function"]["name"] for x in definitions()],
            "model": model_capabilities(provider("VLLM").model),
            "scope": "configuration only; not a provider readiness probe",
        }

    class Session(BaseModel):
        title: str = Field(default="New chat", min_length=1, max_length=120)

    class Chat(BaseModel):
        session_id: UUID
        prompt: str = Field(min_length=1, max_length=12000)

    class Feedback(BaseModel):
        message_id: UUID
        rating: Literal[-1, 1]
        category: str = Field(default="", max_length=80)
        note: str = Field(default="", max_length=2000)

    @app.post("/sessions", status_code=201)
    def session(body: Session, user=Depends(owner)):
        return db.session(user, body.title)

    @app.get("/sessions")
    def sessions(user=Depends(owner)):
        return db.sessions(user)

    @app.get("/sessions/{sid}")
    def messages(sid: UUID, user=Depends(owner)):
        result = db.messages(user, str(sid))
        if result is None:
            raise HTTPException(404, "Session not found")
        return result

    @app.delete("/sessions/{sid}")
    def delete(sid: UUID, user=Depends(owner)):
        media = db.delete_session_media(user, str(sid))
        if media is None:
            raise HTTPException(404, "Session not found")
        for row in media:
            if row["path"]:
                Path(row["path"]).unlink(missing_ok=True)
        return {"deleted": True, "media_deleted": len(media)}

    @app.post("/feedback", status_code=201)
    def feedback(body: Feedback, user=Depends(owner)):
        if not db.feedback(user, str(body.message_id), body.rating, body.category, body.note):
            raise HTTPException(404, "Assistant message not found")
        return {"saved": True}

    @app.post("/chat")
    async def chat(body: Chat, user=Depends(owner)):
        from agents.providers import require

        try:
            require("VLLM")
        except ProviderUnavailable as exc:
            raise HTTPException(503, str(exc)) from exc
        sid = str(body.session_id)
        rows = await run_in_threadpool(db.messages, user, sid)
        if rows is None:
            raise HTTPException(404, "Session not found")
        caps = model_capabilities(provider("VLLM").model)
        output_cap = min(caps["max_output"], 1024)
        trimmed = trim_conversation(
            [{"role": "system", "content": SYSTEM}, *[{"role": r["role"], "content": r["content"]} for r in rows]],
            context_tokens=caps["context"],
            output_tokens=output_cap,
            tools=definitions(),
        )
        history = [*trimmed[1:], {"role": "user", "content": body.prompt}]

        async def events():
            answer = []
            artifacts = []
            try:
                async for event in stream_chat(
                    history, definitions(), lambda name, args: dispatch(db, user, name, args, session_id=sid),
                    max_tokens=output_cap, context_tokens=caps["context"],
                ):
                    if event["type"] == "token":
                        answer.append(event["text"])
                    if event["type"] == "tool":
                        artifacts.append(event)
                    yield json.dumps(event, ensure_ascii=False) + "\n"
                mid = await run_in_threadpool(db.add_exchange, user, sid, body.prompt, "".join(answer), artifacts)
                yield json.dumps({"type": "done", "message_id": mid}) + "\n"
            except Exception:
                log.exception("Chat failed")
                yield (
                    json.dumps({"type": "error", "message": "Inference failed; exchange not committed"})
                    + "\n"
                )

        return StreamingResponse(
            events(),
            media_type="application/x-ndjson",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    async def invoke(name, prompt, user):
        try:
            return await dispatch(db, user, name, {"prompt": prompt})
        except ProviderUnavailable as exc:
            raise HTTPException(503, str(exc)) from exc
        except Exception as exc:
            log.exception("Tool failure")
            raise HTTPException(502, "Provider or queue failed") from exc

    @app.post("/image")
    async def image(body: Prompt, user=Depends(owner)):
        return await invoke("generate_image", body.prompt, user)

    @app.post("/video", status_code=202)
    async def video(body: Prompt, user=Depends(owner)):
        return await invoke("generate_video", body.prompt, user)

    @app.post("/speech")
    async def speech(body: Prompt, user=Depends(owner)):
        return await invoke("generate_speech", body.prompt, user)

    @app.post("/voice")
    async def voice(file: UploadFile = File(...), user=Depends(owner)):
        mime = file.content_type or ""
        if not mime.startswith("audio/"):
            raise HTTPException(415, "Audio file required")
        audio = await file.read(12 * 1024 * 1024 + 1)
        if not audio or len(audio) > 12 * 1024 * 1024:
            raise HTTPException(413, "Audio exceeds 12 MiB or empty")
        try:
            transcript = await transcribe(audio, mime)
            answer = await complete(
                [{"role": "user", "content": f"Answer briefly in 1-3 sentences: {transcript}"}]
            )
            media = await dispatch(db, user, "generate_speech", {"prompt": answer})
            return {"transcript": transcript, "answer": answer, "media": media}
        except ProviderUnavailable as exc:
            raise HTTPException(503, str(exc)) from exc
        except Exception as exc:
            log.exception("Voice provider failed")
            raise HTTPException(502, "Voice provider failed") from exc

    @app.get("/media/{mid}")
    def media(mid: UUID, user=Depends(owner)):
        row = db.media(user, str(mid))
        if not row:
            raise HTTPException(404, "Media not found")
        return {
            "id": row["id"],
            "kind": row["kind"],
            "state": row["state"],
            "url": f"/api/media/{mid}/content" if row["state"] == "completed" else None,
        }

    @app.get("/media/{mid}/content")
    def content(mid: UUID, user=Depends(owner)):
        row = db.media(user, str(mid))
        if not row or row["state"] != "completed" or not row["path"]:
            raise HTTPException(404, "Media not ready")
        return FileResponse(
            row["path"],
            media_type={"image": "image/png", "audio": "audio/wav", "video": "video/mp4"}[row["kind"]],
            headers={"Cache-Control": "private, no-store"},
        )

    @app.delete("/media/{mid}")
    def delete_media(mid: UUID, user=Depends(owner)):
        row = db.delete_media(user, str(mid))
        if not row:
            raise HTTPException(404, "Media not found")
        if row["path"]:
            Path(row["path"]).unlink(missing_ok=True)
        return {"deleted": True}

    register_lab(app, db, owner)
    register_cowork(app, owner)
    register_document_ai(app, owner, db)
    register_community(app, db, owner)
    return app


app = create_app()
