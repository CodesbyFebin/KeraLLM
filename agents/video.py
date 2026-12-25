"""Redis/RQ-backed video queue: durable job IDs, owner-bound polling."""

import os
from agents.providers import ProviderUnavailable


def enqueue(store, owner, prompt, session_id=None):
    if not os.getenv("REDIS_URL") or not os.getenv("VIDEO_MODEL_PATH"):
        raise ProviderUnavailable("Video worker/Redis not configured")
    from redis import Redis
    from rq import Queue

    mid = store.new_media(owner, "video", session_id)
    try:
        q = Queue("kerallm-video", connection=Redis.from_url(os.environ["REDIS_URL"]))
        q.enqueue(
            "inference.video.worker.generate",
            mid,
            prompt,
            job_id=mid,
            job_timeout=3600,
            result_ttl=86400,
            failure_ttl=86400,
        )
        return {"id": mid, "kind": "video", "state": "queued", "url": f"/api/media/{mid}"}
    except Exception:
        store.set_media(mid, "failed")
        raise
