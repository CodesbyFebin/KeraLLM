"""Real, transactional SQLite or PostgreSQL persistence. No in-memory fallback."""

import json
import os
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path
from uuid import uuid4


class Store:
    def __init__(self, url=None):
        self.url = url or os.getenv("DATABASE_URL", "sqlite:///./data/kerallm.db")
        self.postgres = self.url.startswith(("postgresql://", "postgres://"))
        if not self.postgres and not self.url.startswith("sqlite:///"):
            raise ValueError("DATABASE_URL must be sqlite:/// or postgresql://")
        if not self.postgres:
            self.path = Path(self.url[len("sqlite:///") :])
            self.path.parent.mkdir(parents=True, exist_ok=True)

    @contextmanager
    def connection(self):
        if self.postgres:
            import psycopg
            from psycopg.rows import dict_row

            conn = psycopg.connect(self.url, row_factory=dict_row)
        else:
            conn = sqlite3.connect(self.path, timeout=30)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys=ON")
            conn.execute("PRAGMA busy_timeout=30000")
        try:
            yield conn
            conn.commit()
        except BaseException:
            conn.rollback()
            raise
        finally:
            conn.close()

    def run(self, conn, sql, args=()):
        return conn.execute(sql.replace("?", "%s") if self.postgres else sql, args)

    def init(self):
        with self.connection() as conn:
            for sql in (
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
            ):
                self.run(conn, sql)

    def session(self, owner, title):
        sid = str(uuid4())
        with self.connection() as c:
            self.run(c, "INSERT INTO sessions VALUES (?,?,?,?)", (sid, owner, title, time.time()))
        return {"id": sid, "title": title}

    def sessions(self, owner):
        with self.connection() as c:
            return [
                dict(r)
                for r in self.run(
                    c, "SELECT id,title,created FROM sessions WHERE owner=? ORDER BY created DESC", (owner,)
                )
            ]

    def messages(self, owner, sid):
        with self.connection() as c:
            if not self.run(c, "SELECT id FROM sessions WHERE owner=? AND id=?", (owner, sid)).fetchone():
                return None
            rows = [
                dict(r)
                for r in self.run(
                    c,
                    "SELECT m.id,m.role,m.content,m.created,e.events FROM messages m LEFT JOIN message_events e ON e.message_id=m.id WHERE m.session_id=? ORDER BY m.created,m.id",
                    (sid,),
                )
            ]
            for row in rows:
                row["events"] = json.loads(row["events"]) if row["events"] else []
            return rows

    def delete(self, owner, sid):
        with self.connection() as c:
            return self.run(c, "DELETE FROM sessions WHERE owner=? AND id=?", (owner, sid)).rowcount > 0

    def add_exchange(self, owner, sid, prompt, answer, events=None):
        with self.connection() as c:
            if not self.run(c, "SELECT id FROM sessions WHERE owner=? AND id=?", (owner, sid)).fetchone():
                raise KeyError(sid)
            now = time.time()
            ids = [str(uuid4()), str(uuid4())]
            for i, (role, content) in enumerate((("user", prompt), ("assistant", answer))):
                self.run(
                    c,
                    "INSERT INTO messages VALUES (?,?,?,?,?)",
                    (ids[i], sid, role, content, now + i * 0.001),
                )
            self.run(
                c,
                "INSERT INTO message_events VALUES (?,?)",
                (ids[1], json.dumps(events or [], ensure_ascii=False)),
            )
            return ids[1]

    def feedback(self, owner, mid, rating, category, note):
        with self.connection() as c:
            found = self.run(
                c,
                "SELECT m.id FROM messages m JOIN sessions s ON s.id=m.session_id WHERE m.id=? AND s.owner=? AND m.role='assistant'",
                (mid, owner),
            ).fetchone()
            if not found:
                return False
            self.run(
                c,
                "INSERT INTO feedback VALUES (?,?,?,?,?,?)",
                (str(uuid4()), mid, rating, category, note, time.time()),
            )
            return True

    def new_media(self, owner, kind):
        mid = str(uuid4())
        with self.connection() as c:
            self.run(
                c, "INSERT INTO media VALUES (?,?,?,?,?,?)", (mid, owner, kind, "queued", None, time.time())
            )
        return mid

    def set_media(self, mid, state, path=None):
        with self.connection() as c:
            self.run(c, "UPDATE media SET state=?,path=? WHERE id=?", (state, path, mid))

    def media(self, owner, mid):
        with self.connection() as c:
            row = self.run(c, "SELECT * FROM media WHERE id=? AND owner=?", (mid, owner)).fetchone()
            return dict(row) if row else None

    def rate(self, owner, limit):
        bucket = int(time.time() // 60)
        with self.connection() as c:
            self.run(c, "DELETE FROM limits WHERE bucket<?", (bucket - 2,))
            row = self.run(
                c,
                "INSERT INTO limits VALUES (?,?,1) ON CONFLICT(owner,bucket) DO UPDATE SET n=limits.n+1 RETURNING n",
                (owner, bucket),
            ).fetchone()
            return row["n"] <= limit


def configured_users():
    value = json.loads(os.getenv("KERALLM_USERS", "{}"))
    if not isinstance(value, dict) or any(
        not isinstance(k, str) or not isinstance(v, str) or len(v) < 32 for k, v in value.items()
    ):
        raise ValueError("KERALLM_USERS must map user IDs to unique random tokens (32+ chars)")
    if len(set(value.values())) != len(value):
        raise ValueError("KERALLM_USERS tokens must be unique")
    return value
