"""GPU worker for HunyuanVideo 1.5 Diffusers checkpoint."""

import os
import threading
import time

from agents.store import Store
from agents.providers import storage_path

_PIPELINE = None
STALE_SECONDS = int(os.getenv("VIDEO_STALE_SECONDS", "7200"))
HEARTBEAT_SECONDS = int(os.getenv("VIDEO_HEARTBEAT_SECONDS", "30"))


def _pipeline():
    """Load the pipeline once per worker process (the SimpleWorker keeps it cached)."""
    global _PIPELINE
    if _PIPELINE is None:
        import torch
        from diffusers import HunyuanVideo15Pipeline

        pipe = HunyuanVideo15Pipeline.from_pretrained(
            os.environ["VIDEO_MODEL_PATH"], torch_dtype=torch.bfloat16
        )
        pipe.enable_model_cpu_offload()
        _PIPELINE = pipe
    return _PIPELINE


def expire_stale(db, now=None):
    """Fail video jobs whose worker stopped heartbeating beyond VIDEO_STALE_SECONDS."""
    cutoff = (now or time.time()) - STALE_SECONDS
    with db.connection() as c:
        rows = db.run(
            c,
            "SELECT id FROM media WHERE kind='video' AND state IN ('queued','running') "
            "AND COALESCE(heartbeat, created) < ?",
            (cutoff,),
        ).fetchall()
        for row in rows:
            db.run(c, "UPDATE media SET state='failed' WHERE id=?", (row["id"],))
    return len(rows)


def _heartbeat_loop(mid, db, stop):
    while not stop.is_set():
        try:
            db.touch_media(mid)
        except Exception:
            pass
        stop.wait(HEARTBEAT_SECONDS)


def generate(mid: str, prompt: str):
    from uuid import UUID

    UUID(mid)
    db = Store()
    db.init()
    expire_stale(db)
    db.set_media(mid, "running")
    db.touch_media(mid)
    path = storage_path(mid, ".mp4")
    partial = path.with_name(mid + ".partial.mp4")
    stop = threading.Event()
    beat = threading.Thread(target=_heartbeat_loop, args=(mid, db, stop), daemon=True)
    beat.start()
    try:
        from diffusers.utils import export_to_video

        pipe = _pipeline()
        frames = pipe(prompt=prompt, height=480, width=832, num_frames=49, num_inference_steps=30).frames[0]
        export_to_video(frames, str(partial), fps=16)
        partial.replace(path)
        if not db.complete_media(mid, str(path)):
            raise RuntimeError("Video lease lost: job was expired or reassigned")
        return {"id": mid}
    except BaseException:
        partial.unlink(missing_ok=True)
        db.set_media(mid, "failed")
        raise
    finally:
        stop.set()
