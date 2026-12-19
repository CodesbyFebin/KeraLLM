"""Real Transformers ASR (e.g. Whisper multilingual); ffmpeg decoding via pipeline."""

import os
import threading
from contextlib import asynccontextmanager
from fastapi import Depends, FastAPI, UploadFile, File, HTTPException
from inference.common import authorize, model_path

lock = threading.Lock()


@asynccontextmanager
async def lifespan(app):
    from transformers import pipeline

    app.state.pipe = pipeline(
        "automatic-speech-recognition",
        model=model_path(),
        device=os.getenv("DEVICE", "cuda"),
        trust_remote_code=False,
    )
    yield
    del app.state.pipe


app = FastAPI(lifespan=lifespan, dependencies=[Depends(authorize)])


@app.get("/health")
def health():
    return {"ready": hasattr(app.state, "pipe")}


@app.post("/v1/audio/transcriptions")
def recognize(file: UploadFile = File(...)):
    data = file.file.read(12 * 1024 * 1024 + 1)
    if not data or len(data) > 12 * 1024 * 1024:
        raise HTTPException(413, "Audio exceeds 12 MiB or is empty")
    with lock:
        result = app.state.pipe(
            data, chunk_length_s=25, generate_kwargs={"language": "malayalam", "task": "transcribe"}
        )
    return {"text": result["text"]}
