"""Long-lived video worker.

RQ's default worker forks per job, so a cached pipeline would be reloaded every
time. SimpleWorker runs jobs in-process, keeping the model loaded between jobs.
"""

import os

from redis import Redis
from rq import Queue, SimpleWorker

from agents.store import Store
from inference.video import worker


def main():
    connection = Redis.from_url(os.environ["REDIS_URL"])
    queue = Queue("kerallm-video", connection=connection)
    worker.expire_stale(Store())
    SimpleWorker([queue], connection=connection).work(with_scheduler=False)


if __name__ == "__main__":
    main()
