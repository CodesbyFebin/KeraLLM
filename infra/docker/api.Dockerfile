FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml .
COPY agents agents
COPY inference inference
COPY training training
RUN pip install --no-cache-dir .
RUN useradd -m -u 10001 kerallm && mkdir /data && chown kerallm:kerallm /data
USER kerallm
ENV MEDIA_ROOT=/data/media DATABASE_URL=sqlite:////data/kerallm.db
EXPOSE 8080
CMD ["uvicorn","agents.api:app","--host","0.0.0.0","--port","8080"]
