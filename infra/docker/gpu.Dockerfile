# Operator may override to an approved CUDA-compatible Python image.
FROM python:3.12-slim@sha256:df5f432ededef71dda688441d1e57f631b2427541ac6cce5cf65da41745d3f76
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg libsndfile1 && rm -rf /var/lib/apt/lists/*
COPY pyproject.toml uv.lock README.md LICENSE ./
COPY agents agents
COPY inference inference
COPY training training
RUN pip install --no-cache-dir uv==0.14.0 \
 && uv export --frozen --no-dev --extra gpu --no-emit-project --output-file /tmp/requirements.txt \
 && pip install --no-cache-dir -r /tmp/requirements.txt \
 && pip install --no-cache-dir --no-deps . \
 && rm -f /tmp/requirements.txt
RUN useradd -m -u 10001 kerallm && mkdir /data /cache && chown kerallm:kerallm /data /cache
ENV HF_HOME=/cache MEDIA_ROOT=/data/media
USER kerallm
