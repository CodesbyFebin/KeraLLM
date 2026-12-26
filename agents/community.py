"""Authenticated, explicitly shared KeraLab discussions and provenance-only model cards."""
from uuid import UUID, uuid4
from urllib.parse import urlsplit
from typing import Literal
import time

from fastapi import Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field, field_validator

from agents.lab import compact_title


class SharedRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")
    display_name: str = Field(min_length=1, max_length=60)
    publish_confirmed: Literal[True]


class Discussion(SharedRecord):
    title: str = Field(min_length=1, max_length=120)
    body: str = Field(min_length=1, max_length=8000)


class Reply(SharedRecord):
    body: str = Field(min_length=1, max_length=4000)


class ModelCard(SharedRecord):
    title: str = Field(min_length=1, max_length=120)
    body: str = Field(min_length=1, max_length=8000)
    artifact_url: str = Field(min_length=1, max_length=1000)
    revision: str = Field(min_length=1, max_length=120)
    license: str = Field(min_length=1, max_length=200)

    @field_validator("artifact_url")
    @classmethod
    def https_only(cls, value):
        if any(ord(c) < 33 for c in value) or "\\" in value:
            raise ValueError("Use a valid HTTPS artifact URL")
        try:
            parsed = urlsplit(value)
            if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
                raise ValueError("Use an HTTPS URL without credentials")
            if parsed.query or parsed.fragment:
                raise ValueError("Do not publish URLs with query parameters or fragments")
        except ValueError as exc:
            raise ValueError("Use a valid HTTPS artifact URL without credentials or query parameters") from exc
        return value


class Vote(BaseModel):
    model_config = ConfigDict(extra="forbid")
    active: bool


def init_community(db):
    with db.connection() as conn:
        for sql in (
            """CREATE TABLE IF NOT EXISTS lab_publications (
              id TEXT PRIMARY KEY, owner TEXT NOT NULL, kind TEXT NOT NULL,
              title TEXT NOT NULL, body TEXT NOT NULL, display_name TEXT NOT NULL,
              artifact_url TEXT, revision TEXT, license TEXT, created DOUBLE PRECISION NOT NULL)""",
            """CREATE TABLE IF NOT EXISTS lab_replies (
              id TEXT PRIMARY KEY, publication_id TEXT NOT NULL REFERENCES lab_publications(id) ON DELETE CASCADE,
              owner TEXT NOT NULL, display_name TEXT NOT NULL, body TEXT NOT NULL, created DOUBLE PRECISION NOT NULL)""",
            """CREATE TABLE IF NOT EXISTS lab_publication_votes (
              publication_id TEXT NOT NULL REFERENCES lab_publications(id) ON DELETE CASCADE,
              owner TEXT NOT NULL, PRIMARY KEY(publication_id,owner))""",
            "CREATE INDEX IF NOT EXISTS lab_publication_kind ON lab_publications(kind,created)",
            "CREATE INDEX IF NOT EXISTS lab_reply_publication ON lab_replies(publication_id,created)",
        ):
            db.run(conn, sql)


def register_community(app, db, owner):
    def lock_owner(conn, user):
        db.run(conn, "INSERT INTO lab_owner_guard VALUES (?) ON CONFLICT(owner) DO NOTHING", (user,))
        if db.postgres:
            db.run(conn, "SELECT owner FROM lab_owner_guard WHERE owner=? FOR UPDATE", (user,)).fetchone()

    def get_pub(conn, pid, kind, lock=False):
        sql = "SELECT * FROM lab_publications WHERE id=? AND kind=?"
        if lock and db.postgres:
            sql += " FOR UPDATE"
        row = db.run(conn, sql, (pid, kind)).fetchone()
        if not row:
            raise HTTPException(404, "Publication not found")
        return dict(row)

    def details(conn, row, user):
        result = {k: v for k, v in row.items() if k != "owner"}
        result["is_owner"] = row["owner"] == user
        result["votes"] = db.run(conn, "SELECT COUNT(*) AS n FROM lab_publication_votes WHERE publication_id=?", (row["id"],)).fetchone()["n"]
        result["voted"] = db.run(conn, "SELECT 1 FROM lab_publication_votes WHERE publication_id=? AND owner=?", (row["id"], user)).fetchone() is not None
        result["reply_count"] = db.run(conn, "SELECT COUNT(*) AS n FROM lab_replies WHERE publication_id=?", (row["id"],)).fetchone()["n"]
        return result

    def page_details(conn, rows, user):
        """List view in three grouped queries instead of three per row."""
        if not rows:
            return []
        ids = [row["id"] for row in rows]
        marks = ",".join("?" * len(ids))
        votes = {r["publication_id"]: r["n"] for r in db.run(conn, f"SELECT publication_id, COUNT(*) AS n FROM lab_publication_votes WHERE publication_id IN ({marks}) GROUP BY publication_id", ids).fetchall()}
        mine = {r["publication_id"] for r in db.run(conn, f"SELECT publication_id FROM lab_publication_votes WHERE owner=? AND publication_id IN ({marks})", [user, *ids]).fetchall()}
        replies = {r["publication_id"]: r["n"] for r in db.run(conn, f"SELECT publication_id, COUNT(*) AS n FROM lab_replies WHERE publication_id IN ({marks}) GROUP BY publication_id", ids).fetchall()}
        out = []
        for row in rows:
            result = {k: v for k, v in row.items() if k != "owner"}
            result["is_owner"] = row["owner"] == user
            result["votes"] = votes.get(row["id"], 0)
            result["voted"] = row["id"] in mine
            result["reply_count"] = replies.get(row["id"], 0)
            out.append(result)
        return out

    def create(kind, data, user):
        pid = str(uuid4())
        with db.connection() as c:
            lock_owner(c, user)
            count = db.run(c, "SELECT COUNT(*) AS n FROM lab_publications WHERE owner=? AND kind=?", (user, kind)).fetchone()["n"]
            if count >= 25:
                raise HTTPException(409, "Publication limit of 25 per category reached")
            db.run(c, "INSERT INTO lab_publications VALUES (?,?,?,?,?,?,?,?,?,?)",
                   (pid, user, kind, compact_title(data.title), compact_title(data.body),
                    compact_title(data.display_name), getattr(data, "artifact_url", None),
                    compact_title(data.revision) if kind == "models" else None,
                    compact_title(data.license) if kind == "models" else None, time.time()))
            return details(c, get_pub(c, pid, kind), user)

    @app.get("/lab/community/{kind}")
    def list_publications(kind: Literal["discussions", "models"], user=Depends(owner)):
        with db.connection() as c:
            rows = [dict(row) for row in db.run(c, "SELECT * FROM lab_publications WHERE kind=? ORDER BY created DESC LIMIT 100", (kind,)).fetchall()]
            return page_details(c, rows, user)

    @app.post("/lab/community/discussions", status_code=201)
    def create_discussion(data: Discussion, user=Depends(owner)):
        return create("discussions", data, user)

    @app.post("/lab/community/models", status_code=201)
    def create_model(data: ModelCard, user=Depends(owner)):
        return create("models", data, user)

    @app.get("/lab/community/{kind}/{pid}")
    def publication(kind: Literal["discussions", "models"], pid: UUID, user=Depends(owner)):
        with db.connection() as c:
            result = details(c, get_pub(c, str(pid), kind), user)
            result["replies"] = [
                {"id": row["id"], "body": row["body"], "display_name": row["display_name"],
                 "created": row["created"], "is_owner": row["owner"] == user}
                for row in db.run(c, "SELECT * FROM lab_replies WHERE publication_id=? ORDER BY created DESC LIMIT 100", (str(pid),))
            ]
            return result

    @app.delete("/lab/community/{kind}/{pid}")
    def delete_publication(kind: Literal["discussions", "models"], pid: UUID, user=Depends(owner)):
        with db.connection() as c:
            if not db.run(c, "DELETE FROM lab_publications WHERE id=? AND kind=? AND owner=?", (str(pid), kind, user)).rowcount:
                raise HTTPException(404, "Publication not found")
        return {"deleted": True}

    @app.post("/lab/community/{kind}/{pid}/vote")
    def vote(kind: Literal["discussions", "models"], pid: UUID, data: Vote, user=Depends(owner)):
        with db.connection() as c:
            lock_owner(c, user)
            row = get_pub(c, str(pid), kind, lock=True)
            if row["owner"] == user:
                raise HTTPException(403, "Cannot vote on your own publication")
            if data.active:
                exists = db.run(c, "SELECT 1 FROM lab_publication_votes WHERE publication_id=? AND owner=?", (str(pid), user)).fetchone()
                if not exists:
                    count = db.run(c, "SELECT COUNT(*) AS n FROM lab_publication_votes WHERE owner=?", (user,)).fetchone()["n"]
                    if count >= 500:
                        raise HTTPException(409, "Vote limit reached")
                    db.run(c, "INSERT INTO lab_publication_votes VALUES (?,?) ON CONFLICT(publication_id,owner) DO NOTHING", (str(pid), user))
            else:
                db.run(c, "DELETE FROM lab_publication_votes WHERE publication_id=? AND owner=?", (str(pid), user))
            return details(c, row, user)

    @app.post("/lab/community/{kind}/{pid}/replies", status_code=201)
    def reply(kind: Literal["discussions", "models"], pid: UUID, data: Reply, user=Depends(owner)):
        with db.connection() as c:
            lock_owner(c, user)
            get_pub(c, str(pid), kind, lock=True)
            count = db.run(c, "SELECT COUNT(*) AS n FROM lab_replies WHERE owner=?", (user,)).fetchone()["n"]
            if count >= 200:
                raise HTTPException(409, "Reply limit reached")
            rid = str(uuid4())
            db.run(c, "INSERT INTO lab_replies VALUES (?,?,?,?,?,?)",
                   (rid, str(pid), user, compact_title(data.display_name), compact_title(data.body), time.time()))
            return {"id": rid}

    @app.delete("/lab/community/{kind}/{pid}/replies/{rid}")
    def delete_reply(kind: Literal["discussions", "models"], pid: UUID, rid: UUID, user=Depends(owner)):
        with db.connection() as c:
            get_pub(c, str(pid), kind)
            if not db.run(c, "DELETE FROM lab_replies WHERE id=? AND publication_id=? AND owner=?", (str(rid), str(pid), user)).rowcount:
                raise HTTPException(404, "Reply not found")
        return {"deleted": True}
