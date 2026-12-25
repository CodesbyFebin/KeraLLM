"""GPU worker for HunyuanVideo 1.5 Diffusers checkpoint."""

import os
import time

from agents.store import Store
from agents.providers import storage_path

_PIPELINE = None
STALE_SECONDS = int(os.getenv("VIDEO_STALE_SECONDS", "7200"))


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
    """Fail video jobs a killed worker left queued/running beyond VIDEO_STALE_SECONDS."""
    cutoff = (now or time.time()) - STALE_SECONDS
    with db.connection() as c:
        rows = db.run(
            c,
            "SELECT id FROM media WHERE kind='video' AND state IN ('queued','running') AND created < ?",
            (cutoff,),
        ).fetchall()
        for row in rows:
            db.run(c, "UPDATE media SET state='failed' WHERE id=?", (row["id"],))
    return len(rows)


def generate(mid: str, prompt: str):
    from uuid import UUID

    UUID(mid)
    db = Store()
    db.init()
    expire_stale(db)
    db.set_media(mid, "running")
    path = storage_path(mid, ".mp4")
    partial = path.with_name(mid + ".partial.mp4")
    try:
        from diffusers.utils import export_to_video

        pipe = _pipeline()
        frames = pipe(prompt=prompt, height=480, width=832, num_frames=49, num_inference_steps=30).frames[0]
        export_to_video(frames, str(partial), fps=16)
        partial.replace(path)
        db.set_media(mid, "completed", str(path))
        return {"id": mid}
    except BaseException:
        partial.unlink(missing_ok=True)
        db.set_media(mid, "failed")
        raise
