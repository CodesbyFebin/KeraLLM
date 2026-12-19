"""Actual Diffusers FLUX.2 Klein inference; no fabricated images."""

import io
import os
import threading
from contextlib import asynccontextmanager
from fastapi import Depends, FastAPI
from fastapi.responses import Response
from inference.common import authorize, model_path, ImageRequest

lock = threading.Lock()


@asynccontextmanager
async def lifespan(app):
    import torch
    from diffusers import Flux2KleinPipeline

    app.state.pipe = Flux2KleinPipeline.from_pretrained(model_path(), torch_dtype=torch.bfloat16)
    device = os.getenv("DEVICE", "cuda")
    app.state.pipe.to(device)
    yield
    del app.state.pipe


app = FastAPI(lifespan=lifespan, dependencies=[Depends(authorize)])


@app.get("/health")
def health():
    return {"ready": hasattr(app.state, "pipe")}


@app.post("/v1/images/generations")
def generate(body: ImageRequest):
    with lock:
        image = app.state.pipe(
            prompt=body.prompt,
            width=body.width,
            height=body.height,
            num_inference_steps=int(os.getenv("IMAGE_STEPS", "4")),
            guidance_scale=float(os.getenv("IMAGE_GUIDANCE", "1.0")),
        ).images[0]
    buf = io.BytesIO()
    image.save(buf, format="PNG")
    return Response(buf.getvalue(), media_type="image/png")
