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

    def test_concurrent_media_delete_has_one_winner_and_no_error(self):
        import threading

        mid = self.store.new_media("alice", "image")
        results, errors = [], []
        barrier = threading.Barrier(4)

        def delete():
            barrier.wait()
            try:
                results.append(self.store.delete_media("alice", mid) is not None)
            except Exception as exc:  # pragma: no cover - failure path
                errors.append(exc)

        threads = [threading.Thread(target=delete) for _ in range(4)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(errors, [])
        self.assertEqual(sum(results), 1)

    def test_session_delete_serializes_concurrent_media_creation(self):
        import threading

        sid = self.store.session("alice", "race")["id"]
        barrier = threading.Barrier(2)
        created, removed, errors = [], [], []

        def create():
            barrier.wait()
            try:
                created.append(self.store.new_media("alice", "image", sid))
            except KeyError:
                pass
            except Exception as exc:
                errors.append(exc)

        def delete():
            barrier.wait()
            try:
                removed.extend(self.store.delete_session_media("alice", sid))
            except Exception as exc:
                errors.append(exc)

        threads = [threading.Thread(target=create), threading.Thread(target=delete)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertEqual(errors, [])
        self.assertEqual([r["id"] for r in removed], created)
        self.assertEqual(self.store.media_for_session("alice", sid), [])
        with self.assertRaises(KeyError):
            self.store.new_media("alice", "image", sid)

    def test_other_users_media_is_not_deleted(self):
        mid = self.store.new_media("bob", "image")
        self.assertEqual(self.client.delete(f"/media/{mid}", headers=AUTH).status_code, 404)
        self.assertIsNotNone(self.store.media("bob", mid))


if __name__ == "__main__":
    unittest.main()
