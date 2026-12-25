"""Video worker: stale jobs are expired and the pipeline is cached per process."""

import tempfile
import time
import unittest
from pathlib import Path

from agents.store import Store
from inference.video import worker


class VideoWorkerTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.db = Store("sqlite:///" + str(Path(self.dir.name) / "video.db"))
        self.db.init()

    def test_expire_stale_fails_only_old_unfinished_video_jobs(self):
        old = self.db.new_media("alice", "video")
        fresh = self.db.new_media("alice", "video")
        done = self.db.new_media("alice", "video")
        self.db.set_media(done, "completed", "/tmp/x.mp4")
        with self.db.connection() as c:
            self.db.run(c, "UPDATE media SET state='running' WHERE id=?", (old,))
            self.db.run(c, "UPDATE media SET created=? WHERE id=?", (time.time() - worker.STALE_SECONDS - 60, old))
            self.db.run(c, "UPDATE media SET state='running' WHERE id=?", (fresh,))
        self.assertEqual(worker.expire_stale(self.db), 1)
        self.assertEqual(self.db.media("alice", old)["state"], "failed")
        self.assertEqual(self.db.media("alice", fresh)["state"], "running")
        self.assertEqual(self.db.media("alice", done)["state"], "completed")

    def test_heartbeat_keeps_a_long_running_job_alive(self):
        mid = self.db.new_media("alice", "video")
        self.db.set_media(mid, "running")
        with self.db.connection() as c:
            self.db.run(c, "UPDATE media SET created=? WHERE id=?", (time.time() - worker.STALE_SECONDS - 60, mid))
        self.db.touch_media(mid)
        self.assertEqual(worker.expire_stale(self.db), 0)
        self.assertEqual(self.db.media("alice", mid)["state"], "running")

    def test_completion_is_lease_fenced(self):
        mid = self.db.new_media("alice", "video")
        self.db.set_media(mid, "running")
        self.assertTrue(self.db.complete_media(mid, "/tmp/a.mp4"))
        self.assertFalse(self.db.complete_media(mid, "/tmp/b.mp4"))
        self.assertEqual(self.db.media("alice", mid)["path"], "/tmp/a.mp4")
        lost = self.db.new_media("alice", "video")
        self.db.set_media(lost, "failed")
        self.assertFalse(self.db.complete_media(lost, "/tmp/c.mp4"))

    def test_recovery_loop_expires_stale_jobs(self):
        import threading
        from inference.video import run_worker

        old = self.db.new_media("alice", "video")
        with self.db.connection() as c:
            self.db.run(c, "UPDATE media SET created=? WHERE id=?", (time.time() - worker.STALE_SECONDS - 60, old))
        stop = threading.Event()
        t = threading.Thread(target=run_worker.recover_forever, args=(stop, 0.01, lambda: self.db), daemon=True)
        t.start()
        deadline = time.time() + 5
        while time.time() < deadline and self.db.media("alice", old)["state"] != "failed":
            time.sleep(0.02)
        stop.set()
        t.join(timeout=2)
        self.assertEqual(self.db.media("alice", old)["state"], "failed")

    def test_pipeline_is_loaded_once(self):
        worker._PIPELINE = None
        calls = []

        class FakePipe:
            def enable_model_cpu_offload(self):
                pass

        import sys
        import types

        torch = types.ModuleType("torch")
        torch.bfloat16 = "bf16"
        diffusers = types.ModuleType("diffusers")

        class FakePipeline:
            @staticmethod
            def from_pretrained(path, **kwargs):
                calls.append(path)
                return FakePipe()

        diffusers.HunyuanVideo15Pipeline = FakePipeline
        saved = {k: sys.modules.get(k) for k in ("torch", "diffusers")}
        sys.modules["torch"] = torch
        sys.modules["diffusers"] = diffusers
        self.addCleanup(lambda: [sys.modules.__setitem__(k, v) if v else sys.modules.pop(k, None) for k, v in saved.items()])
        self.addCleanup(setattr, worker, "_PIPELINE", None)
        import os

        os.environ["VIDEO_MODEL_PATH"] = "/models/video"
        self.addCleanup(os.environ.pop, "VIDEO_MODEL_PATH", None)
        first, second = worker._pipeline(), worker._pipeline()
        self.assertIs(first, second)
        self.assertEqual(calls, ["/models/video"])


if __name__ == "__main__":
    unittest.main()
