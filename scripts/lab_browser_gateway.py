"""Ephemeral real FastAPI gateway for Playwright browser integration tests."""
import json
import os
import tempfile
from pathlib import Path

import uvicorn


def main():
    with tempfile.TemporaryDirectory(prefix="keralab-e2e-") as tmp:
        os.environ["DATABASE_URL"] = "sqlite:///" + str(Path(tmp) / "e2e.db")
        os.environ["KERALLM_USERS"] = json.dumps({"host": "a"*40, "entrant": "b"*40})
        os.environ["RATE_LIMIT_FREE"] = "1000"
        os.environ.pop("SARVAM_API_KEY", None)
        uvicorn.run("agents.api:app", host="127.0.0.1", port=8184, log_level="warning")


if __name__ == "__main__":
    main()
