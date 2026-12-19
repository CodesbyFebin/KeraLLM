# Operator may override to an approved CUDA-compatible Python image.
FROM python:3.12-slim
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg libsndfile1 && rm -rf /var/lib/apt/lists/*
COPY pyproject.toml .
COPY agents agents
COPY inference inference
COPY training training
RUN pip install --no-cache-dir '.[gpu]'
RUN useradd -m -u 10001 kerallm && mkdir /data /cache && chown kerallm:kerallm /data /cache
ENV HF_HOME=/cache MEDIA_ROOT=/data/media
USER kerallm
