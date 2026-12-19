"""Transformers text-to-audio inference with real waveforms; checkpoint configurable."""

import io
import os
import threading
from contextlib import asynccontextmanager
from fastapi import Depends, FastAPI
from fastapi.responses import Response
from inference.common import authorize, model_path, SpeechRequest

lock = threading.Lock()


@asynccontextmanager
async def lifespan(app):
    from transformers import pipeline

    app.state.pipe = pipeline(
        "text-to-audio", model=model_path(), device=os.getenv("DEVICE", "cuda"), trust_remote_code=False
    )
    yield
    del app.state.pipe


app = FastAPI(lifespan=lifespan, dependencies=[Depends(authorize)])


@app.get("/health")
def health():
    return {"ready": hasattr(app.state, "pipe")}


@app.post("/v1/audio/speech")
def speech(body: SpeechRequest):
    import numpy as np
    from scipy.io.wavfile import write

    with lock:
        result = app.state.pipe(body.input)
    audio = np.asarray(result["audio"]).squeeze()
    if audio.ndim != 1:
        raise ValueError("Expected mono waveform")
    if not np.all(np.isfinite(audio)):
        raise ValueError("Non-finite waveform")
    buf = io.BytesIO()
    write(buf, int(result["sampling_rate"]), (np.clip(audio, -1, 1) * 32767).astype(np.int16))
    return Response(buf.getvalue(), media_type="audio/wav")
