"""Schema migrations: fresh database, legacy adoption, and a new migration."""

import os
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from agents import migrations
from agents.migrations import applied_versions, apply_migrations
from agents.store import Store


class MigrationTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.db_path = Path(self.dir.name) / "migrations.db"
        self.db = Store(os.environ.get("TEST_DATABASE_URL") or "sqlite:///" + str(self.db_path))

    def columns(self, conn, table):
        if self.db.postgres:
            rows = self.db.run(
                conn,
                "SELECT column_name AS name FROM information_schema.columns WHERE table_name=? AND table_schema=current_schema()",
                (table,),
            ).fetchall()
        else:
            rows = self.db.run(conn, f"PRAGMA table_info({table})").fetchall()
        return {row["name"] for row in rows}

    def test_init_records_baseline_and_is_idempotent(self):
        self.db.init()
        with self.db.connection() as c:
            self.assertIn(1, applied_versions(self.db, c))
            self.db.run(c, "SELECT id FROM sessions LIMIT 1").fetchall()
        self.assertEqual(self.db.init(), [])

    def test_legacy_database_is_adopted_without_losing_rows(self):
        if self.db.postgres:
            self.skipTest("legacy fixture creates a raw SQLite file")
        conn = sqlite3.connect(self.db_path)
        conn.execute(
            "CREATE TABLE sessions (id TEXT PRIMARY KEY, owner TEXT NOT NULL, title TEXT NOT NULL, created DOUBLE PRECISION NOT NULL)"
        )
        conn.execute("INSERT INTO sessions VALUES ('legacy-1','alice','old',1.0)")
        conn.commit()
        conn.close()

        self.assertEqual(self.db.init(), [1, 2, 3, 4])
        with self.db.connection() as c:
            row = self.db.run(c, "SELECT title FROM sessions WHERE id=?", ("legacy-1",)).fetchone()
        self.assertEqual(row["title"], "old")

    def test_new_migration_runs_once(self):
        self.db.init()
        second = (
            5,
            "add session pin flag",
            ("ALTER TABLE sessions ADD COLUMN pinned INTEGER NOT NULL DEFAULT 0",),
        )
        with mock.patch.object(migrations, "MIGRATIONS", migrations.MIGRATIONS + (second,)):
            with self.db.connection() as c:
                self.assertEqual(apply_migrations(self.db, c), [5])
                self.assertEqual(applied_versions(self.db, c), [1, 2, 3, 4, 5])
            with self.db.connection() as c:
                self.assertEqual(apply_migrations(self.db, c), [])
                self.assertIn("pinned", self.columns(c, "sessions"))


if __name__ == "__main__":
    unittest.main()
