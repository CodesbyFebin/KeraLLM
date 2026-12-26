"""Real, transactional SQLite or PostgreSQL persistence. No in-memory fallback."""

import json
import os
import sqlite3
import time
import threading
from contextlib import contextmanager
from pathlib import Path
from uuid import uuid4

from agents.migrations import apply_migrations
from agents.sql import postgres_placeholders


class Store:
    def __init__(self, url=None):
        self.url = url or os.getenv("DATABASE_URL", "sqlite:///./data/kerallm.db")
        self.postgres = self.url.startswith(("postgresql://", "postgres://"))
        if not self.postgres and not self.url.startswith("sqlite:///"):
            raise ValueError("DATABASE_URL must be sqlite:/// or postgresql://")
        self.pool = None
        self._pool_lock = threading.Lock()
        if not self.postgres:
            self.path = Path(self.url[len("sqlite:///") :])
            self.path.parent.mkdir(parents=True, exist_ok=True)

    def _postgres_pool(self):
        with self._pool_lock:
            if self.pool is None:
                from psycopg.rows import dict_row
                from psycopg_pool import ConnectionPool

                self.pool = ConnectionPool(
                    self.url,
                    min_size=1,
                    max_size=int(os.getenv("DB_POOL_MAX", "10")),
                    kwargs={"row_factory": dict_row},
                    open=True,
                )
        return self.pool

    def close(self):
        """Release pooled server connections on application/worker shutdown."""
        with self._pool_lock:
            if self.pool is not None:
                self.pool.close()
                self.pool = None

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    @contextmanager
    def connection(self):
        if self.postgres:
            with self._postgres_pool().connection() as conn:
                try:
                    yield conn
                    conn.commit()
                except BaseException:
                    conn.rollback()
                    raise
            return
        else:
            conn = sqlite3.connect(self.path, timeout=30)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys=ON")
            conn.execute("PRAGMA busy_timeout=30000")
            conn.execute("PRAGMA journal_mode=WAL")
        try:
            yield conn
            conn.commit()
        except BaseException:
            conn.rollback()
            raise
        finally:
            conn.close()

    def run(self, conn, sql, args=()):
        return conn.execute(postgres_placeholders(sql) if self.postgres else sql, args)

    def init(self):
        with self.connection() as conn:
            return apply_migrations(self, conn)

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

    def delete_session_media(self, owner, sid):
        """Serialize media creation and session deletion; return latest paths."""
        with self.connection() as c:
            if not self.postgres:
                self.run(c, "BEGIN IMMEDIATE")
            lock = " FOR UPDATE" if self.postgres else ""
            if not self.run(c, "SELECT id FROM sessions WHERE owner=? AND id=?" + lock, (owner, sid)).fetchone():
                return None
            rows = self.run(c, "DELETE FROM media WHERE owner=? AND session_id=? RETURNING *", (owner, sid)).fetchall()
            self.run(c, "DELETE FROM sessions WHERE owner=? AND id=?", (owner, sid))
            return rows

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

    def new_media(self, owner, kind, session_id=None):
        mid = str(uuid4())
        with self.connection() as c:
            if session_id is not None:
                if not self.postgres:
                    self.run(c, "BEGIN IMMEDIATE")
                lock = " FOR UPDATE" if self.postgres else ""
                if not self.run(c, "SELECT id FROM sessions WHERE owner=? AND id=?" + lock, (owner, session_id)).fetchone():
                    raise KeyError(session_id)
            self.run(
                c,
                "INSERT INTO media (id, owner, kind, state, path, created, session_id) VALUES (?,?,?,?,?,?,?)",
                (mid, owner, kind, "queued", None, time.time(), session_id),
            )
        return mid

    def media_for_session(self, owner, sid):
        with self.connection() as c:
            return self.run(c, "SELECT * FROM media WHERE owner=? AND session_id=?", (owner, sid)).fetchall()

    def delete_media(self, owner, mid):
        """Delete one media row; only the caller whose DELETE removed it wins."""
        with self.connection() as c:
            return self.run(c, "DELETE FROM media WHERE owner=? AND id=? RETURNING *", (owner, mid)).fetchone()

    def set_media(self, mid, state, path=None):
        with self.connection() as c:
            return self.run(c, "UPDATE media SET state=?,path=? WHERE id=?", (state, path, mid)).rowcount > 0

    def claim_media(self, mid, token, when=None):
        """Take a unique lease token on a queued (or retried) job."""
        with self.connection() as c:
            return self.run(
                c,
                "UPDATE media SET state='running', lease=?, heartbeat=? WHERE id=? AND state IN ('queued','failed')",
                (token, when or time.time(), mid),
            ).rowcount > 0

    def touch_media(self, mid, token=None, when=None):
        """Heartbeat bound to the lease token; False means the lease was lost."""
        with self.connection() as c:
            if token is None:
                return self.run(c, "UPDATE media SET heartbeat=? WHERE id=?", (when or time.time(), mid)).rowcount > 0
            return self.run(
                c,
                "UPDATE media SET heartbeat=? WHERE id=? AND state='running' AND lease=?",
                (when or time.time(), mid, token),
            ).rowcount > 0

    def complete_media(self, mid, path, token):
        """Lease-fenced completion: only the current lease holder can finish the job."""
        with self.connection() as c:
            return self.run(
                c,
                "UPDATE media SET state='completed',path=? WHERE id=? AND state='running' AND lease=?",
                (path, mid, token),
            ).rowcount > 0

    def fail_media(self, mid, token):
        """Fail the job only if this attempt still holds the lease."""
        with self.connection() as c:
            return self.run(
                c, "UPDATE media SET state='failed' WHERE id=? AND lease=?", (mid, token)
            ).rowcount > 0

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
    """Return {user: [tokens]} from KERALLM_USERS.

    A user's value may be a single token or a list of up to four tokens, so a
    token can be rotated (add the new token, deploy, remove the old one)
    without locking the user out.
    """
    value = json.loads(os.getenv("KERALLM_USERS", "{}"))
    if not isinstance(value, dict):
        raise ValueError("KERALLM_USERS must map user IDs to random tokens (32+ chars)")
    users = {}
    seen = set()
    for username, raw in value.items():
        tokens = [raw] if isinstance(raw, str) else raw
        if (
            not isinstance(username, str)
            or not username.strip()
            or not isinstance(tokens, list)
            or not 1 <= len(tokens) <= 4
            or any(not isinstance(token, str) or len(token) < 32 for token in tokens)
        ):
            raise ValueError("KERALLM_USERS must map user IDs to random tokens (32+ chars)")
        if len(set(tokens)) != len(tokens) or any(token in seen for token in tokens):
            raise ValueError("KERALLM_USERS tokens must be unique")
        seen.update(tokens)
        users[username] = tokens
    return users
