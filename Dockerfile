FROM python:3.12-slim@sha256:df5f432ededef71dda688441d1e57f631b2427541ac6cce5cf65da41745d3f76
RUN apt-get update && apt-get install -y --no-install-recommends fonts-noto-core && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY pyproject.toml uv.lock README.md LICENSE ./
COPY agents agents
COPY inference inference
COPY training training
RUN pip install --no-cache-dir uv==0.14.0 \
 && uv export --frozen --no-dev --no-emit-project --output-file /tmp/requirements.txt \
 && pip install --no-cache-dir -r /tmp/requirements.txt \
 && pip install --no-cache-dir --no-deps . \
 && rm -f /tmp/requirements.txt
RUN useradd -m -u 10001 kerallm && mkdir /data && chown kerallm:kerallm /data
USER kerallm
ENV MEDIA_ROOT=/data/media DATABASE_URL=sqlite:////data/kerallm.db PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
EXPOSE 8080
HEALTHCHECK --interval=15s --timeout=5s --retries=5 CMD ["python","-c","import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/health', timeout=3)"]
CMD ["uvicorn","agents.api:app","--host","0.0.0.0","--port","8080"]
