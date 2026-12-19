"""Run live end-to-end checks against configured deployment, never a fake provider."""

import argparse
import json
import os
import time
from pathlib import Path
import httpx


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--all", action="store_true", help="Require text, image, video, speech and voice")
    p.add_argument("--audio", help="Real Malayalam utterance WAV for voice check")
    a = p.parse_args()
    url = os.environ["KERALLM_API_URL"].rstrip("/")
    token = os.environ["KERALLM_TOKEN"]
    if a.all and not a.audio:
        p.error("--all requires --audio")
    with httpx.Client(
        trust_env=False, base_url=url, headers={"Authorization": "Bearer " + token}, timeout=360
    ) as c:

        def req(method, path, **kwargs):
            r = c.request(method, path, **kwargs)
            r.raise_for_status()
            return r

        sid = req("POST", "/sessions", json={"title": "Live smoke check"}).json()["id"]
        try:
            caps = req("GET", "/capabilities").json()
            if not caps["text"]:
                raise RuntimeError("Text provider not configured")
            content = ""
            done = False
            with c.stream(
                "POST", "/chat", json={"session_id": sid, "prompt": "മലയാളത്തിൽ ഒരു ചെറിയ അഭിവാദ്യം നൽകുക."}
            ) as r:
                r.raise_for_status()
                for line in r.iter_lines():
                    e = json.loads(line)
                    if e["type"] == "error":
                        raise RuntimeError(e["message"])
                    if e["type"] == "token":
                        content += e["text"]
                    if e["type"] == "done":
                        done = True
            assert done and content.strip()
            assert req("GET", "/sessions/" + sid).json()[-1]["content"] == content
            print("PASS live text stream and persistence")

            def check_media(result, magic):
                mid = result["id"]
                deadline = time.monotonic() + 3600
                while time.monotonic() < deadline:
                    row = req("GET", "/media/" + mid).json()
                    if row["state"] == "failed":
                        raise RuntimeError("Generation failed")
                    if row["state"] == "completed":
                        data = req("GET", "/media/" + mid + "/content").content
                        if magic == b"ftyp":
                            assert data[4:8] == magic
                        else:
                            assert data.startswith(magic)
                        print("PASS live", row["kind"], len(data), "bytes")
                        return
                    time.sleep(5)
                raise TimeoutError(mid)

            for endpoint, tool, prompt, magic in [
                ("image", "generate_image", "A Kerala landscape at dawn", b"\x89PNG"),
                ("speech", "generate_speech", "നമസ്കാരം", b"RIFF"),
                ("video", "generate_video", "A calm ocean wave", b"ftyp"),
            ]:
                if tool in caps["tools"]:
                    check_media(req("POST", "/" + endpoint, json={"prompt": prompt}).json(), magic)
                elif a.all:
                    raise RuntimeError(tool + " not configured")
                else:
                    print("NOT RUN", tool, "provider not configured")
            if a.audio:
                f = Path(a.audio)
                voice = req("POST", "/voice", files={"file": (f.name, f.read_bytes(), "audio/wav")}).json()
                assert voice["transcript"] and voice["answer"]
                check_media(voice["media"], b"RIFF")
                print("PASS voice transcription → answer → audio")
        finally:
            req("DELETE", "/sessions/" + sid)


if __name__ == "__main__":
    main()
