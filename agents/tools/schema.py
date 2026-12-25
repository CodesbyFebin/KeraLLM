import os
from pathlib import Path
from starlette.concurrency import run_in_threadpool
from pydantic import BaseModel, Field, ConfigDict
from agents.config import provider
from agents.providers import media_bytes, save_bytes, search, require


class Prompt(BaseModel):
    model_config = ConfigDict(extra="forbid")
    prompt: str = Field(min_length=1, max_length=4000)


class Search(BaseModel):
    model_config = ConfigDict(extra="forbid")
    query: str = Field(min_length=1, max_length=500)


def definitions():
    items = []
    for name, provider_name, schema, description in [
        ("generate_image", "FLUX", Prompt, "Generate a PNG image"),
        ("generate_video", "VIDEO", Prompt, "Queue a video generation job"),
        ("generate_speech", "TTS", Prompt, "Speak Malayalam text as WAV"),
        ("web_search", "SEARCH", Search, "Search the web for sources"),
    ]:
        p = provider(provider_name)
        enabled = (
            (os.getenv("REDIS_URL") and os.getenv("VIDEO_MODEL_PATH"))
            if name == "generate_video"
            else (p.url and (p.model or name == "web_search"))
        )
        if enabled:
            items.append(
                {
                    "type": "function",
                    "function": {
                        "name": name,
                        "description": description,
                        "parameters": schema.model_json_schema(),
                    },
                }
            )
    return items


async def dispatch(store, owner, name, args, session_id=None):
    if name == "web_search":
        return {"results": await search(Search.model_validate(args).query)}
    prompt = Prompt.model_validate(args).prompt
    if name == "generate_video":
        from agents.video import enqueue

        return await run_in_threadpool(enqueue, store, owner, prompt, session_id)
    kind = {
        "generate_image": ("FLUX", "/images/generations", ".png", "image"),
        "generate_speech": ("TTS", "/audio/speech", ".wav", "audio"),
    }.get(name)
    if kind is None:
        raise ValueError("Unknown tool")
    provider_name, endpoint, suffix, media_kind = kind
    require(provider_name)
    mid = await run_in_threadpool(store.new_media, owner, media_kind, session_id)
    try:
        data = await media_bytes(
            provider_name,
            endpoint,
            {"prompt": prompt, "response_format": "b64_json"}
            if media_kind == "image"
            else {"input": prompt, "response_format": "wav", "voice": os.getenv("TTS_VOICE", "default")},
        )
        path = await run_in_threadpool(save_bytes, mid, suffix, data)
        if not await run_in_threadpool(store.set_media, mid, "completed", path):
            await run_in_threadpool(Path(path).unlink, missing_ok=True)
            raise RuntimeError("Media was deleted before publication")
        return {"id": mid, "kind": media_kind, "state": "completed", "url": f"/api/media/{mid}/content"}
    except Exception:
        await run_in_threadpool(store.set_media, mid, "failed")
        raise
