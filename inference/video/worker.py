"""GPU worker for HunyuanVideo 1.5 Diffusers checkpoint.

Each attempt takes a unique lease token; heartbeats, completion and failure are
bound to that token, so a stale worker can never overwrite another attempt's
result. Output is published under an attempt-specific file name.
"""

import os
import re
import threading
import time
from pathlib import Path
from uuid import uuid4

from agents.store import Store
from agents.providers import storage_path

_PIPELINE = None
STALE_SECONDS = int(os.getenv("VIDEO_STALE_SECONDS", "7200"))
HEARTBEAT_SECONDS = int(os.getenv("VIDEO_HEARTBEAT_SECONDS", "30"))
ORPHAN_SECONDS = int(os.getenv("VIDEO_ORPHAN_SECONDS", "3600"))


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
    """Atomically fail video jobs whose lease stopped heartbeating.

    State and heartbeat are rechecked inside the same UPDATE, so a worker that
    heartbeats concurrently is never expired by a stale read.
    """
    cutoff = (now or time.time()) - STALE_SECONDS
    with db.connection() as c:
        return db.run(
            c,
            "UPDATE media SET state='failed' WHERE kind='video' AND state IN ('queued','running') "
            "AND COALESCE(heartbeat, created) < ?",
            (cutoff,),
        ).rowcount


ATTEMPT_FILE = re.compile(r"^[0-9a-f-]{36}\.[0-9a-f]{32}\.(partial\.)?mp4$")


def cleanup_orphans(db, now=None, max_age=None):
    """Delete stale attempt files that no media row references and no lease owns.

    Only the exact attempt naming pattern is touched, files of active leases are
    skipped, and referenced paths are re-read in the same connection.
    """
    root = Path(os.getenv("MEDIA_ROOT", "./data/media"))
    if not root.exists():
        return 0
    cutoff = (now or time.time()) - (ORPHAN_SECONDS if max_age is None else max_age)
    removed = 0
    for f in root.iterdir():
        if f.is_symlink() or not ATTEMPT_FILE.fullmatch(f.name):
            continue
        try:
            if not f.is_file() or f.stat().st_mtime >= cutoff:
                continue
            token = f.name.split(".")[1]
            # A single statement sees either the active attempt or its completed
            # path. Two SELECTs at READ COMMITTED can miss an intervening commit.
            with db.connection() as c:
                protected = db.run(
                    c,
                    "SELECT id FROM media WHERE path=? OR (lease=? AND state IN ('queued','running')) LIMIT 1",
                    (str(f.resolve()), token),
                ).fetchone()
            if protected:
                continue
            f.unlink()
            removed += 1
        except FileNotFoundError:
            continue  # another cleanup/deletion won
    return removed


def _heartbeat_loop(mid, token, db, stop):
    while not stop.is_set():
        try:
            if not db.touch_media(mid, token):
                return
        except Exception:
            pass
        stop.wait(HEARTBEAT_SECONDS)


def generate(mid: str, prompt: str):
    from uuid import UUID

    UUID(mid)
    with Store() as db:
        db.init()
        expire_stale(db)
        token = uuid4().hex
        if not db.claim_media(mid, token):
            raise RuntimeError("Video job is not claimable (already leased or finished)")
        path = storage_path(mid, f".{token}.mp4")
        partial = storage_path(mid, f".{token}.partial.mp4")
        stop = threading.Event()
        heartbeat = threading.Thread(target=_heartbeat_loop, args=(mid, token, db, stop), daemon=True)
        heartbeat.start()
        try:
            from diffusers.utils import export_to_video

            pipe = _pipeline()
            frames = pipe(prompt=prompt, height=480, width=832, num_frames=49, num_inference_steps=30).frames[0]
            export_to_video(frames, str(partial), fps=16)
            partial.replace(path)
            if not db.complete_media(mid, str(path), token):
                path.unlink(missing_ok=True)
                raise RuntimeError("Video lease lost: job was expired or reassigned")
            return {"id": mid}
        except BaseException:
            partial.unlink(missing_ok=True)
            path.unlink(missing_ok=True)
            db.fail_media(mid, token)
            raise
        finally:
            stop.set()
            heartbeat.join()
