"""KeraLab persistence and exact-match competitions. No server-side user code execution."""
import hashlib
import json
import time
from uuid import UUID, uuid4
from typing import Literal, Any

from fastapi import Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field, field_validator

MAX_JSON = 5 * 1024 * 1024
MAX_ROWS = 50_000


class LabRecord(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=False)


class DatasetInput(LabRecord):
    title: str = Field(min_length=1, max_length=120)
    source: str = Field(min_length=1, max_length=500)
    license: str = Field(min_length=1, max_length=200)
    rights_confirmed: Literal[True]
    rows: list[dict[str, Any]] = Field(min_length=1, max_length=MAX_ROWS)


class NotebookInput(LabRecord):
    title: str = Field(min_length=1, max_length=120)
    cells: list[str] = Field(min_length=1, max_length=50)
    dataset_id: UUID | None = None

    @field_validator("cells")
    @classmethod
    def cell_limit(cls, value):
        if any(len(cell) > 50_000 for cell in value):
            raise ValueError("50,000 characters per cell maximum")
        return value


class NotebookUpdate(NotebookInput):
    version: int = Field(ge=1)


class CompetitionInput(LabRecord):
    title: str = Field(min_length=1, max_length=120)
    description: str = Field(min_length=1, max_length=3000)
    dataset_id: UUID
    label: str = Field(min_length=1, max_length=120)
    publish_confirmed: Literal[True]


class SubmissionInput(LabRecord):
    predictions: list[str] = Field(min_length=1, max_length=MAX_ROWS)
    display_name: str = Field(min_length=1, max_length=60)
    publish_confirmed: Literal[True]

    @field_validator("predictions")
    @classmethod
    def label_limit(cls, value):
        if any(len(label) > 1000 for label in value):
            raise ValueError("Labels must be at most 1,000 characters")
        return value


def canonical(value):
    try:
        data = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
        if len(data.encode("utf-8")) > MAX_JSON:
            raise HTTPException(413, "KeraLab record exceeds 5 MiB")
        return data
    except (ValueError, UnicodeError, RecursionError) as exc:
        raise HTTPException(422, "Expected valid finite UTF-8 JSON") from exc


def compact_title(value):
    value = value.strip()
    if not value:
        raise HTTPException(422, "Nonblank metadata is required")
    return value


def init_lab(db):
    with db.connection() as conn:
        for sql in (
            """CREATE TABLE IF NOT EXISTS lab_datasets (
            id TEXT PRIMARY KEY, owner TEXT NOT NULL, title TEXT NOT NULL, source TEXT NOT NULL,
            license TEXT NOT NULL, rows_json TEXT NOT NULL, row_count INTEGER NOT NULL,
            sha256 TEXT NOT NULL, created DOUBLE PRECISION NOT NULL)""",
            """CREATE TABLE IF NOT EXISTS lab_notebooks (
            id TEXT PRIMARY KEY, owner TEXT NOT NULL, title TEXT NOT NULL, cells_json TEXT NOT NULL,
            dataset_id TEXT REFERENCES lab_datasets(id) ON DELETE SET NULL,
            version INTEGER NOT NULL, updated DOUBLE PRECISION NOT NULL)""",
            """CREATE TABLE IF NOT EXISTS lab_competitions (
            id TEXT PRIMARY KEY, owner TEXT NOT NULL, title TEXT NOT NULL, description TEXT NOT NULL,
            features_json TEXT NOT NULL, labels_json TEXT NOT NULL, license TEXT NOT NULL,
            source TEXT NOT NULL, items_sha256 TEXT NOT NULL, item_count INTEGER NOT NULL, closed INTEGER NOT NULL DEFAULT 0,
            created DOUBLE PRECISION NOT NULL)""",
            """CREATE TABLE IF NOT EXISTS lab_submissions (
            competition_id TEXT NOT NULL REFERENCES lab_competitions(id) ON DELETE CASCADE,
            owner TEXT NOT NULL, display_name TEXT NOT NULL, correct INTEGER NOT NULL, total INTEGER NOT NULL,
            created DOUBLE PRECISION NOT NULL, PRIMARY KEY (competition_id, owner))""",
            "CREATE TABLE IF NOT EXISTS lab_owner_guard (owner TEXT PRIMARY KEY)",
            "CREATE INDEX IF NOT EXISTS lab_dataset_owner ON lab_datasets(owner,created)",
            "CREATE INDEX IF NOT EXISTS lab_notebook_owner ON lab_notebooks(owner,updated)",
        ):
            db.run(conn, sql)


def register_lab(app, db, owner):
    def quota(conn, user, table, limit):
        # Internal table constants only. A write locks the owner guard in SQLite;
        # PostgreSQL locks the corresponding row before counting/creating.
        db.run(conn, "INSERT INTO lab_owner_guard VALUES (?) ON CONFLICT(owner) DO NOTHING", (user,))
        if db.postgres:
            db.run(conn, "SELECT owner FROM lab_owner_guard WHERE owner=? FOR UPDATE", (user,)).fetchone()
        count = db.run(conn, f"SELECT COUNT(*) AS n FROM {table} WHERE owner=?", (user,)).fetchone()["n"]
        if count >= limit:
            raise HTTPException(409, f"Workspace limit of {limit} records reached")

    def owned_dataset(conn, user, did):
        row = db.run(conn, "SELECT * FROM lab_datasets WHERE id=? AND owner=?", (did, user)).fetchone()
        if not row:
            raise HTTPException(404, "Dataset not found")
        return dict(row)

    def notebook(conn, user, nid):
        row = db.run(conn, "SELECT * FROM lab_notebooks WHERE id=? AND owner=?", (nid, user)).fetchone()
        if not row:
            raise HTTPException(404, "Notebook not found")
        result = dict(row)
        result.pop("owner")
        result["cells"] = json.loads(result.pop("cells_json"))
        return result

    def owned_competition(conn, cid, lock=False):
        sql = "SELECT * FROM lab_competitions WHERE id=?"
        if lock and db.postgres:
            sql += " FOR UPDATE"
        row = db.run(conn, sql, (cid,)).fetchone()
        if not row:
            raise HTTPException(404, "Competition not found")
        return dict(row)

    def competition_info(row, user, detailed=False):
        result = {key: row[key] for key in ("id", "title", "description", "license", "source", "items_sha256", "created")}
        result.update(closed=bool(row["closed"]), is_host=row["owner"] == user,
                      item_count=row["item_count"], metric="exact_match")
        if detailed:
            result["items"] = json.loads(row["features_json"])
        return result

    @app.get("/lab/datasets")
    def list_datasets(user=Depends(owner)):
        with db.connection() as c:
            return [dict(row) for row in db.run(c, """SELECT id,title,source,license,row_count,sha256,created
                          FROM lab_datasets WHERE owner=? ORDER BY created DESC LIMIT 200""", (user,))]

    @app.post("/lab/datasets", status_code=201)
    def create_dataset(body: DatasetInput, user=Depends(owner)):
        data = canonical(body.rows)
        digest = hashlib.sha256(data.encode()).hexdigest()
        did = str(uuid4())
        with db.connection() as c:
            quota(c, user, "lab_datasets", 20)
            db.run(c, "INSERT INTO lab_datasets VALUES (?,?,?,?,?,?,?,?,?)",
                   (did, user, compact_title(body.title), compact_title(body.source),
                    compact_title(body.license), data, len(body.rows), digest, time.time()))
        return {"id": did, "sha256": digest, "row_count": len(body.rows)}

    @app.get("/lab/datasets/{did}")
    def get_dataset(did: UUID, user=Depends(owner)):
        with db.connection() as c:
            result = owned_dataset(c, user, str(did))
            result.pop("owner")
            result["rows"] = json.loads(result.pop("rows_json"))
            return result

    @app.delete("/lab/datasets/{did}")
    def delete_dataset(did: UUID, user=Depends(owner)):
        with db.connection() as c:
            # Detach notebooks and advance their version, so stale editors cannot silently overwrite.
            db.run(c, """UPDATE lab_notebooks SET dataset_id=NULL,version=version+1,updated=?
                   WHERE dataset_id=? AND owner=?""", (time.time(), str(did), user))
            if not db.run(c, "DELETE FROM lab_datasets WHERE id=? AND owner=?", (str(did), user)).rowcount:
                raise HTTPException(404, "Dataset not found")
        return {"deleted": True}

    @app.get("/lab/notebooks")
    def list_notebooks(user=Depends(owner)):
        with db.connection() as c:
            return [dict(row) for row in db.run(c, """SELECT id,title,dataset_id,version,updated
                      FROM lab_notebooks WHERE owner=? ORDER BY updated DESC LIMIT 200""", (user,))]

    @app.post("/lab/notebooks", status_code=201)
    def create_notebook(body: NotebookInput, user=Depends(owner)):
        nid, did = str(uuid4()), str(body.dataset_id) if body.dataset_id else None
        with db.connection() as c:
            quota(c, user, "lab_notebooks", 100)
            if did:
                owned_dataset(c, user, did)
            db.run(c, "INSERT INTO lab_notebooks VALUES (?,?,?,?,?,?,?)",
                   (nid, user, compact_title(body.title), canonical(body.cells), did, 1, time.time()))
            return notebook(c, user, nid)

    @app.get("/lab/notebooks/{nid}")
    def get_notebook(nid: UUID, user=Depends(owner)):
        with db.connection() as c:
            return notebook(c, user, str(nid))

    @app.post("/lab/notebooks/{nid}")
    def update_notebook(nid: UUID, body: NotebookUpdate, user=Depends(owner)):
        did = str(body.dataset_id) if body.dataset_id else None
        with db.connection() as c:
            notebook(c, user, str(nid))
            if did:
                owned_dataset(c, user, did)
            result = db.run(c, """UPDATE lab_notebooks SET title=?,cells_json=?,dataset_id=?,version=version+1,updated=?
                         WHERE id=? AND owner=? AND version=?""",
                         (compact_title(body.title), canonical(body.cells), did, time.time(), str(nid), user, body.version))
            if not result.rowcount:
                raise HTTPException(409, "Notebook changed; reload before saving")
            return notebook(c, user, str(nid))

    @app.delete("/lab/notebooks/{nid}")
    def delete_notebook(nid: UUID, user=Depends(owner)):
        with db.connection() as c:
            if not db.run(c, "DELETE FROM lab_notebooks WHERE id=? AND owner=?", (str(nid), user)).rowcount:
                raise HTTPException(404, "Notebook not found")
        return {"deleted": True}

    @app.get("/lab/competitions")
    def list_competitions(user=Depends(owner)):
        with db.connection() as c:
            # Only explicitly published contests, never private datasets.
            return [competition_info(dict(r), user) for r in db.run(
                c, """SELECT id,owner,title,description,license,source,items_sha256,item_count,closed,created
                       FROM lab_competitions ORDER BY created DESC LIMIT 100""")]

    @app.post("/lab/competitions", status_code=201)
    def create_competition(body: CompetitionInput, user=Depends(owner)):
        cid = str(uuid4())
        with db.connection() as c:
            quota(c, user, "lab_competitions", 10)
            dataset = owned_dataset(c, user, str(body.dataset_id))
            rows = json.loads(dataset["rows_json"])
            if len(rows) < 2 or len(rows) > 1000:
                raise HTTPException(422, "Competitions require 2–1,000 labeled rows")
            labels = [row.get(body.label) for row in rows]
            if any(not isinstance(v, str) or not v or len(v) > 1000 for v in labels):
                raise HTTPException(422, "Each row must have a nonempty string label (max 1,000 characters)")
            items = [{k: v for k, v in row.items() if k != body.label} for row in rows]
            if any(not item for item in items):
                raise HTTPException(422, "Rows need at least one non-label field")
            db.run(c, """INSERT INTO lab_competitions
                   (id,owner,title,description,features_json,labels_json,license,source,items_sha256,item_count,closed,created)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
                   (cid, user, compact_title(body.title), compact_title(body.description),
                    canonical(items), canonical(labels), dataset["license"], dataset["source"],
                    hashlib.sha256(canonical(items).encode()).hexdigest(), len(items), 0, time.time()))
            return competition_info(owned_competition(c, cid), user)

    @app.get("/lab/competitions/{cid}")
    def get_competition(cid: UUID, user=Depends(owner)):
        with db.connection() as c:
            result = competition_info(owned_competition(c, str(cid)), user, detailed=True)
            result["leaderboard"] = [dict(r) for r in db.run(c, """SELECT display_name,correct,total,created
                FROM lab_submissions WHERE competition_id=? ORDER BY correct DESC,created ASC""", (str(cid),))]
            return result

    @app.post("/lab/competitions/{cid}/close")
    def close_competition(cid: UUID, user=Depends(owner)):
        with db.connection() as c:
            if not db.run(c, """UPDATE lab_competitions SET closed=1 WHERE id=? AND owner=?""",
                          (str(cid), user)).rowcount:
                raise HTTPException(404, "Competition not found")
        return {"closed": True}

    @app.delete("/lab/competitions/{cid}")
    def delete_competition(cid: UUID, user=Depends(owner)):
        with db.connection() as c:
            if not db.run(c, "DELETE FROM lab_competitions WHERE id=? AND owner=?", (str(cid), user)).rowcount:
                raise HTTPException(404, "Competition not found")
        return {"deleted": True}

    @app.post("/lab/competitions/{cid}/submit", status_code=201)
    def submit(cid: UUID, body: SubmissionInput, user=Depends(owner)):
        canonical(body.predictions)
        with db.connection() as c:
            if not db.postgres:
                db.run(c, "BEGIN IMMEDIATE")
            row = owned_competition(c, str(cid), lock=True)
            if row["owner"] == user:
                raise HTTPException(403, "Contest hosts cannot submit")
            if row["closed"]:
                raise HTTPException(409, "Competition is closed")
            labels = json.loads(row["labels_json"])
            if len(labels) != len(body.predictions):
                raise HTTPException(422, "One prediction per item, in the original order, is required")
            correct = sum(a == b for a, b in zip(labels, body.predictions))
            updated = db.run(c, """INSERT INTO lab_submissions VALUES (?,?,?,?,?,?)
                  ON CONFLICT(competition_id,owner) DO NOTHING""",
                  (str(cid), user, compact_title(body.display_name), correct, len(labels), time.time()))
            if not updated.rowcount:
                raise HTTPException(409, "One final submission per account is allowed")
            return {"correct": correct, "total": len(labels), "accuracy": correct / len(labels)}
