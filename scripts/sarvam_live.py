"""Opt-in live authenticated Sarvam STT/OCR test using user-supplied files.
Run against a configured KeraLLM gateway; this consumes Sarvam credits.
"""
import argparse
import os
import time
from pathlib import Path

import httpx


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gateway", default="http://127.0.0.1:8080")
    parser.add_argument("--audio", type=Path, help="MP3 clip under 30 s")
    parser.add_argument("--document", type=Path, help="PDF or PNG document")
    parser.add_argument("--confirm-billing", action="store_true")
    args = parser.parse_args()
    if not args.confirm_billing or not (args.audio or args.document):
        parser.error("Provide a fixture and --confirm-billing")
    token = os.environ.get("KERALLM_GATEWAY_TOKEN")
    if not token:
        parser.error("Set KERALLM_GATEWAY_TOKEN in the environment")
    base = args.gateway.rstrip("/") + "/cowork/sarvam"
    with httpx.Client(headers={"Authorization": "Bearer " + token}, timeout=75) as client:
        if args.audio:
            with args.audio.open("rb") as f:
                response = client.post(base + "/transcribe", files={"file": (args.audio.name, f, "audio/mpeg")},
                                       data={"mode": "transcribe", "language": "ml-IN"})
            response.raise_for_status()
            result = response.json()
            assert result["model"] == "saaras:v4" and result["text"].strip()
            print("Live STT returned", len(result["text"]), "characters")
        if args.document:
            mime = {".pdf": "application/pdf", ".png": "image/png", ".jpg": "image/jpeg",
                    ".jpeg": "image/jpeg"}.get(args.document.suffix.lower())
            if mime is None:
                parser.error("Choose PDF/PNG/JPEG")
            with args.document.open("rb") as f:
                response = client.post(base + "/document", files={"file": (args.document.name, f, mime)},
                                       data={"operation": "parse", "language": "ml-IN"})
            response.raise_for_status()
            job = response.json()["id"]
            print("Submitted authenticated document job", job)
            for _ in range(60):
                response = client.get(base + "/document/" + job)
                response.raise_for_status()
                result = response.json()
                if result["status"] == "completed":
                    assert any(p["text"].strip() for p in result["pages"])
                    print("Live OCR returned", len(result["pages"]), "pages")
                    return
                if result["status"] in ("failed", "rejected", "partially_completed"):
                    raise SystemExit("Provider returned " + result["status"])
                time.sleep(5)
            raise SystemExit("Job still pending; resume from authenticated job list")


if __name__ == "__main__":
    main()
