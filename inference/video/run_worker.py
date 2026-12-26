"""Long-lived video worker with periodic stale-job recovery.

RQ's default worker forks per job, so a cached pipeline would be reloaded every
time. SimpleWorker runs jobs in-process, keeping the model loaded between jobs.
A background thread re-runs stale-job expiry every VIDEO_RECOVERY_SECONDS, so a
killed worker's jobs are recovered even when no new job arrives.
"""

import os
import threading

from redis import Redis
from rq import Queue, SimpleWorker

from agents.store import Store
from inference.video import worker

RECOVERY_SECONDS = int(os.getenv("VIDEO_RECOVERY_SECONDS", "300"))


def recover_forever(stop=None, interval=RECOVERY_SECONDS, store_factory=Store):
    stop = stop or threading.Event()
    while not stop.is_set():
        try:
            with store_factory() as store:
                worker.expire_stale(store)
                worker.cleanup_orphans(store)
        except Exception:
            pass
        stop.wait(interval)
    return stop


def main():
    connection = Redis.from_url(os.environ["REDIS_URL"])
    queue = Queue("kerallm-video", connection=connection)
    with Store() as store:
        worker.expire_stale(store)
        worker.cleanup_orphans(store)
    threading.Thread(target=recover_forever, daemon=True).start()
    SimpleWorker([queue], connection=connection).work(with_scheduler=False)


if __name__ == "__main__":
    main()
