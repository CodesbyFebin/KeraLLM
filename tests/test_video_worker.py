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

    def test_lease_tokens_fence_heartbeat_completion_and_failure(self):
        mid = self.db.new_media("alice", "video")
        self.assertTrue(self.db.claim_media(mid, "token-a"))
        self.assertFalse(self.db.claim_media(mid, "token-b"))  # already leased
        self.assertFalse(self.db.touch_media(mid, "token-b"))
        self.assertTrue(self.db.touch_media(mid, "token-a"))
        self.assertFalse(self.db.complete_media(mid, "/tmp/b.mp4", "token-b"))
        self.assertFalse(self.db.fail_media(mid, "token-b"))
        self.assertEqual(self.db.media("alice", mid)["state"], "running")
        self.assertTrue(self.db.complete_media(mid, "/tmp/a.mp4", "token-a"))
        self.assertEqual(self.db.media("alice", mid)["path"], "/tmp/a.mp4")
        self.assertFalse(self.db.complete_media(mid, "/tmp/c.mp4", "token-a"))  # already completed
        lost = self.db.new_media("alice", "video")
        self.db.claim_media(lost, "token-x")
        self.db.set_media(lost, "failed")  # expired by recovery
        self.assertFalse(self.db.complete_media(lost, "/tmp/d.mp4", "token-x"))

    def test_failed_job_can_be_reclaimed_with_a_new_token(self):
        mid = self.db.new_media("alice", "video")
        self.db.claim_media(mid, "token-a")
        self.db.fail_media(mid, "token-a")
        self.assertTrue(self.db.claim_media(mid, "token-b"))
        self.assertEqual(self.db.media("alice", mid)["state"], "running")

    def test_concurrent_claims_have_exactly_one_winner(self):
        import threading

        mid = self.db.new_media("alice", "video")
        results = []
        barrier = threading.Barrier(4)

        def claim(i):
            barrier.wait()
            results.append(self.db.claim_media(mid, f"t{i}"))

        threads = [threading.Thread(target=claim, args=(i,)) for i in range(4)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(sum(results), 1)

    def test_orphan_cleanup_removes_only_unreferenced_old_attempt_files(self):
        import os
        from pathlib import Path

        root = Path(self.dir.name) / "media"
        root.mkdir()
        os.environ["MEDIA_ROOT"] = str(root)
        self.addCleanup(os.environ.pop, "MEDIA_ROOT", None)
        job = "11111111-2222-3333-4444-555555555555"
        token = "a" * 32
        kept = root / f"{job}.{token}.mp4"
        kept.write_bytes(b"x")
        mid = self.db.new_media("alice", "video")
        self.db.claim_media(mid, token)
        self.db.complete_media(mid, str(kept), token)
        stale_partial = root / f"{job}.{'b' * 32}.partial.mp4"
        stale_attempt = root / f"{job}.{'c' * 32}.mp4"
        fresh_partial = root / f"{job}.{'d' * 32}.partial.mp4"
        foreign = root / "notes.mp4"  # not an attempt name: never touched
        live_lease = root / f"{job}.{'e' * 32}.mp4"  # belongs to an active lease
        live = self.db.new_media("alice", "video")
        self.db.claim_media(live, "e" * 32)
        for f in (stale_partial, stale_attempt, fresh_partial, foreign, live_lease):
            f.write_bytes(b"x")
        old = time.time() - 7200
        for f in (stale_partial, stale_attempt, foreign, live_lease):
            os.utime(f, (old, old))
        self.assertEqual(worker.cleanup_orphans(self.db), 2)
        self.assertTrue(kept.exists())
        self.assertTrue(fresh_partial.exists())
        self.assertTrue(foreign.exists())
        self.assertTrue(live_lease.exists())
        self.assertFalse(stale_partial.exists())
        self.assertFalse(stale_attempt.exists())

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
