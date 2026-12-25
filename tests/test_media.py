"""Session-scoped media rows: deleting a session removes its media and files."""

import os
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from agents.api import create_app
from agents.store import Store

TOKEN = "c" * 40
AUTH = {"Authorization": f"Bearer {TOKEN}"}


class MediaTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.env = os.environ.copy()
        self.addCleanup(self.restore_env)
        os.environ["KERALLM_USERS"] = '{"alice":"' + TOKEN + '"}'
        os.environ["RATE_LIMIT_FREE"] = "100"
        self.store = Store(os.environ.get("TEST_DATABASE_URL") or "sqlite:///" + str(Path(self.dir.name) / "media.db"))
        self.client = TestClient(create_app(self.store))
        self.client.__enter__()
        self.addCleanup(self.client.__exit__, None, None, None)

    def restore_env(self):
        os.environ.clear()
        os.environ.update(self.env)

    def test_session_delete_removes_its_media_rows_and_files(self):
        sid = self.client.post("/sessions", headers=AUTH, json={"title": "x"}).json()["id"]
        path = Path(self.dir.name) / "img.png"
        path.write_bytes(b"png")
        mid = self.store.new_media("alice", "image", sid)
        self.store.set_media(mid, "completed", str(path))
        r = self.client.delete(f"/sessions/{sid}", headers=AUTH)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["media_deleted"], 1)
        self.assertFalse(path.exists())
        self.assertIsNone(self.store.media("alice", mid))

    def test_media_delete_endpoint_removes_row_and_file(self):
        path = Path(self.dir.name) / "a.wav"
        path.write_bytes(b"wav")
        mid = self.store.new_media("alice", "audio")
        self.store.set_media(mid, "completed", str(path))
        self.assertEqual(self.client.delete(f"/media/{mid}", headers=AUTH).status_code, 200)
        self.assertFalse(path.exists())
        self.assertEqual(self.client.delete(f"/media/{mid}", headers=AUTH).status_code, 404)

    def test_other_users_media_is_not_deleted(self):
        mid = self.store.new_media("bob", "image")
        self.assertEqual(self.client.delete(f"/media/{mid}", headers=AUTH).status_code, 404)
        self.assertIsNotNone(self.store.media("bob", mid))


if __name__ == "__main__":
    unittest.main()
