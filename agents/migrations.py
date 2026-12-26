"""Ordered, idempotent schema migrations for SQLite and PostgreSQL.

`Store.init()` calls :func:`apply_migrations`. Each migration runs once inside
the caller's transaction and is recorded in `schema_migrations`, so adding a
column or index later is a new entry in `MIGRATIONS` rather than an edit to
the baseline. Migration 1 is the original schema and is written with
`IF NOT EXISTS`, so databases created before this table existed are adopted
on their next start without losing data.
"""

import time

# (version, name, statements). Append new migrations; never edit an applied one.
MIGRATIONS = (
    (
        1,
        "baseline schema",
        (
            "CREATE TABLE IF NOT EXISTS sessions (id TEXT PRIMARY KEY, owner TEXT NOT NULL, title TEXT NOT NULL, created DOUBLE PRECISION NOT NULL)",
            "CREATE TABLE IF NOT EXISTS messages (id TEXT PRIMARY KEY, session_id TEXT NOT NULL REFERENCES sessions(id) ON DELETE CASCADE, role TEXT NOT NULL, content TEXT NOT NULL, created DOUBLE PRECISION NOT NULL)",
            "CREATE TABLE IF NOT EXISTS message_events (message_id TEXT PRIMARY KEY REFERENCES messages(id) ON DELETE CASCADE, events TEXT NOT NULL)",
            "CREATE TABLE IF NOT EXISTS feedback (id TEXT PRIMARY KEY, message_id TEXT NOT NULL REFERENCES messages(id) ON DELETE CASCADE, rating INTEGER NOT NULL CHECK(rating IN (-1,1)), category TEXT NOT NULL, note TEXT NOT NULL, created DOUBLE PRECISION NOT NULL)",
            "CREATE TABLE IF NOT EXISTS media (id TEXT PRIMARY KEY, owner TEXT NOT NULL, kind TEXT NOT NULL, state TEXT NOT NULL, path TEXT, created DOUBLE PRECISION NOT NULL)",
            "CREATE TABLE IF NOT EXISTS limits (owner TEXT NOT NULL, bucket INTEGER NOT NULL, n INTEGER NOT NULL, PRIMARY KEY(owner,bucket))",
            "CREATE TABLE IF NOT EXISTS document_jobs (id TEXT PRIMARY KEY, owner TEXT NOT NULL, operation TEXT NOT NULL, upstream TEXT NOT NULL, digest TEXT NOT NULL, mime TEXT NOT NULL, name TEXT NOT NULL, created DOUBLE PRECISION NOT NULL)",
            "CREATE INDEX IF NOT EXISTS document_jobs_owner ON document_jobs(owner,created)",
            "CREATE INDEX IF NOT EXISTS sessions_owner ON sessions(owner,created)",
            "CREATE INDEX IF NOT EXISTS messages_session ON messages(session_id,created)",
        ),
    ),
    (
        2,
        "media_session",
        (
            "ALTER TABLE media ADD COLUMN session_id TEXT",
        ),
    ),
    (
        3,
        "media_heartbeat",
        (
            "ALTER TABLE media ADD COLUMN heartbeat DOUBLE PRECISION",
        ),
    ),
    (
        4,
        "media_lease",
        (
            "ALTER TABLE media ADD COLUMN lease TEXT",
        ),
    ),
)


def apply_migrations(store, conn):
    """Apply pending migrations on *conn*; return the versions applied now."""
    store.run(
        conn,
        "CREATE TABLE IF NOT EXISTS schema_migrations (version INTEGER PRIMARY KEY, name TEXT NOT NULL, applied DOUBLE PRECISION NOT NULL)",
    )
    applied = {row["version"] for row in store.run(conn, "SELECT version FROM schema_migrations").fetchall()}
    newly_applied = []
    for version, name, statements in MIGRATIONS:
        if version in applied:
            continue
        for sql in statements:
            store.run(conn, sql)
        store.run(
            conn,
            "INSERT INTO schema_migrations (version, name, applied) VALUES (?,?,?)",
            (version, name, time.time()),
        )
        newly_applied.append(version)
    return newly_applied


def applied_versions(store, conn):
    rows = store.run(conn, "SELECT version FROM schema_migrations ORDER BY version").fetchall()
    return [row["version"] for row in rows]
