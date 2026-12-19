"""GPU worker for HunyuanVideo 1.5 Diffusers checkpoint."""

import os
from agents.store import Store
from agents.providers import storage_path


def generate(mid: str, prompt: str):
    from uuid import UUID

    UUID(mid)
    db = Store()
    db.init()
    db.set_media(mid, "running")
    path = storage_path(mid, ".mp4")
    partial = path.with_name(mid + ".partial.mp4")
    try:
        import torch
        from diffusers import HunyuanVideo15Pipeline
        from diffusers.utils import export_to_video

        pipe = HunyuanVideo15Pipeline.from_pretrained(
            os.environ["VIDEO_MODEL_PATH"], torch_dtype=torch.bfloat16
        )
        pipe.enable_model_cpu_offload()
        frames = pipe(prompt=prompt, height=480, width=832, num_frames=49, num_inference_steps=30).frames[0]
        export_to_video(frames, str(partial), fps=16)
        partial.replace(path)
        db.set_media(mid, "completed", str(path))
        return {"id": mid}
    except BaseException:
        partial.unlink(missing_ok=True)
        db.set_media(mid, "failed")
        raise
