"""Optional integration test against a real isolated Redis and actual RQ queue."""

import os
import tempfile
import unittest
from pathlib import Path
from agents.store import Store
from agents.video import enqueue


@unittest.skipUnless(os.getenv("TEST_REDIS_URL"), "No real test Redis configured")
class RedisTest(unittest.TestCase):
    def test_queue_and_ownership(self):
        from redis import Redis
        from rq.job import Job

        old = os.environ.copy()
        try:
            os.environ["REDIS_URL"] = os.environ["TEST_REDIS_URL"]
            os.environ["VIDEO_MODEL_PATH"] = "operator-selected-checkpoint"
            with tempfile.TemporaryDirectory() as root:
                db = Store("sqlite:///" + str(Path(root) / "jobs.db"))
                db.init()
                result = enqueue(db, "alice", "actual queue integration test")
                redis = Redis.from_url(os.environ["REDIS_URL"])
                job = Job.fetch(result["id"], connection=redis)
                self.assertEqual(job.func_name, "inference.video.worker.generate")
                self.assertEqual(job.args[0], result["id"])
                self.assertEqual(db.media("alice", result["id"])["state"], "queued")
                self.assertIsNone(db.media("bob", result["id"]))
                job.delete(remove_from_queue=True)
        finally:
            os.environ.clear()
            os.environ.update(old)
