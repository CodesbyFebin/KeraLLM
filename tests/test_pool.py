"""Real PostgreSQL pool reuse and bounded concurrent acquisition."""
import os
import unittest
from concurrent.futures import ThreadPoolExecutor
from agents.store import Store


class PoolTests(unittest.TestCase):
    @unittest.skipUnless(os.getenv("TEST_DATABASE_URL"), "Requires real PostgreSQL")
    def test_real_pool_reuses_backend_connections(self):
        with Store(os.environ["TEST_DATABASE_URL"]) as store:
            def query(_):
                with store.connection() as conn:
                    return store.run(conn, "SELECT pg_backend_pid() AS pid").fetchone()["pid"]

            with ThreadPoolExecutor(max_workers=8) as executor:
                pids = list(executor.map(query, range(40)))
            pool = store.pool
            self.assertLessEqual(len(set(pids)), pool.max_size)
            self.assertLess(len(set(pids)), len(pids))
            self.assertIs(store._postgres_pool(), pool)
        self.assertTrue(pool.closed)
        self.assertIsNone(store.pool)
