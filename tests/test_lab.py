"""Integration tests using the actual authenticated API and physical database."""
import hashlib
import json
import os
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient
from agents.api import create_app
from agents.store import Store

ALICE = {"Authorization": "Bearer " + "a" * 40}
BOB = {"Authorization": "Bearer " + "b" * 40}
CAROL = {"Authorization": "Bearer " + "c" * 40}


class LabTests(unittest.TestCase):
    def setUp(self):
        root = tempfile.TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.old_env = os.environ.copy()
        self.addCleanup(self.restore_env)
        os.environ["KERALLM_USERS"] = json.dumps({"lab-alice": "a"*40, "lab-bob": "b"*40, "lab-carol": "c"*40})
        os.environ["RATE_LIMIT_FREE"] = "1000"
        self.db = Store(os.environ.get("TEST_DATABASE_URL") or "sqlite:///" + str(Path(root.name)/"lab.db"))
        self.client = TestClient(create_app(self.db))
        self.client.__enter__()
        self.addCleanup(self.client.__exit__, None, None, None)
        with self.db.connection() as c:
            for table in ("lab_submissions", "lab_competitions", "lab_notebooks", "lab_datasets", "limits"):
                self.db.run(c, f"DELETE FROM {table} WHERE owner IN (?,?,?)", ("lab-alice", "lab-bob", "lab-carol"))

    def restore_env(self):
        os.environ.clear()
        os.environ.update(self.old_env)

    def data(self):
        rows = [{"text": "നമസ്കാരം", "label": "hello"}, {"text": "നന്ദി", "label": "thanks"}, {"text": "വീട്", "label": "house"}]
        body = {"title": "Malayalam examples", "source": "Authored test examples", "license": "CC0", "rights_confirmed": True, "rows": rows}
        response = self.client.post("/lab/datasets", headers=ALICE, json=body)
        self.assertEqual(response.status_code, 201, response.text)
        return response.json(), rows

    def test_record_routes_require_authorization(self):
        dataset, _ = self.data()
        item = {"title": "Private notebook", "cells": ["print(42)"], "dataset_id": dataset["id"]}
        result = self.client.post("/lab/notebooks", headers=ALICE, json=item)
        self.assertEqual(result.status_code, 201)
        notebook = "/lab/notebooks/" + result.json()["id"]
        data = "/lab/datasets/" + dataset["id"]
        for headers in ({}, {"Authorization": "Bearer " + "z" * 40}):
            for route in ("/lab/datasets", "/lab/notebooks", data, notebook, "/lab/competitions"):
                self.assertEqual(self.client.get(route, headers=headers).status_code, 401)
            for route in (data, notebook):
                self.assertEqual(self.client.delete(route, headers=headers).status_code, 401)
            self.assertEqual(self.client.post("/lab/notebooks", headers=headers, json=item).status_code, 401)
            self.assertEqual(self.client.post(notebook, headers=headers, json=dict(item, version=1)).status_code, 401)
        self.assertEqual(self.client.get(notebook, headers=ALICE).json()["cells"], item["cells"])
        self.assertEqual(self.client.get(data, headers=ALICE).status_code, 200)

    def test_datasets_persist_and_isolate(self):
        result, rows = self.data()
        url = "/lab/datasets/" + result["id"]
        self.assertEqual(self.client.get("/lab/datasets").status_code, 401)
        self.assertEqual(self.client.get(url, headers=BOB).status_code, 404)
        self.assertEqual(self.client.get("/lab/datasets", headers=BOB).json(), [])
        self.assertEqual(self.client.get(url, headers=ALICE).json()["rows"], rows)
        encoded = json.dumps(rows, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
        self.assertEqual(result["sha256"], hashlib.sha256(encoded).hexdigest())
        with TestClient(create_app(Store(self.db.url))) as reopened:
            self.assertEqual(reopened.get(url, headers=ALICE).json()["rows"], rows)
        self.assertEqual(self.client.delete(url, headers=BOB).status_code, 404)
        self.assertEqual(self.client.delete(url, headers=ALICE).status_code, 200)
        self.assertEqual(self.client.get(url, headers=ALICE).status_code, 404)

    def test_notebook_ownership_conflicts_and_detach(self):
        result, _ = self.data()
        record = {"title": "Notebook", "cells": ["print('കേരളം')"], "dataset_id": result["id"]}
        self.assertEqual(self.client.post("/lab/notebooks", headers=BOB, json=record).status_code, 404)
        r = self.client.post("/lab/notebooks", headers=ALICE, json=record)
        self.assertEqual(r.status_code, 201, r.text)
        path = "/lab/notebooks/" + r.json()["id"]
        self.assertEqual(self.client.get(path, headers=BOB).status_code, 404)
        change = dict(record, cells=["print(len(dataset))"], version=1)
        self.assertEqual(self.client.post(path, headers=BOB, json=change).status_code, 404)
        self.assertEqual(self.client.post(path, headers=ALICE, json=change).json()["version"], 2)
        self.assertEqual(self.client.post(path, headers=ALICE, json=change).status_code, 409)
        self.assertEqual(self.client.get(path, headers=ALICE).json()["cells"], change["cells"])
        self.assertEqual(self.client.delete("/lab/datasets/"+result["id"], headers=ALICE).status_code, 200)
        record = self.client.get(path, headers=ALICE).json()
        self.assertIsNone(record["dataset_id"])
        self.assertEqual(record["version"], 3)
        self.assertEqual(self.client.delete(path, headers=BOB).status_code, 404)
        self.assertEqual(self.client.delete(path, headers=ALICE).status_code, 200)

    def test_real_competition_scores_hidden_labels_and_lifecycle(self):
        d, rows = self.data()
        body = {"title": "Translation labels", "description": "Classify the inputs", "dataset_id": d["id"],
                "label": "label", "publish_confirmed": True}
        self.assertEqual(self.client.post("/lab/competitions", headers=BOB, json=body).status_code, 404)
        self.assertEqual(self.client.post("/lab/competitions", headers=ALICE, json=dict(body,publish_confirmed=False)).status_code, 422)
        res = self.client.post("/lab/competitions", headers=ALICE, json=body)
        self.assertEqual(res.status_code, 201, res.text)
        path = "/lab/competitions/" + res.json()["id"]
        shown = self.client.get(path, headers=BOB).json()
        self.assertEqual(shown["items"], [{"text": row["text"]} for row in rows])
        for secret in ("labels_json","owner","dataset_sha256"):
            self.assertNotIn(secret, shown)
        self.assertEqual(shown["leaderboard"], [])
        self.assertEqual(self.client.get("/lab/competitions",headers=BOB).json()[0]["item_count"],3)
        entry = {"predictions": ["hello","wrong","house"],"display_name":"Malayalam reader","publish_confirmed":True}
        self.assertEqual(self.client.post(path+"/submit",headers=ALICE,json=entry).status_code,403)
        self.assertEqual(self.client.post(path+"/submit",headers=BOB,json=dict(entry,predictions=["hello"])).status_code,422)
        response = self.client.post(path+"/submit",headers=BOB,json=entry)
        self.assertEqual(response.status_code,201,response.text)
        self.assertEqual(response.json(),{"correct":2,"total":3,"accuracy":2/3})
        self.assertEqual(self.client.post(path+"/submit",headers=BOB,json=entry).status_code,409)
        self.assertEqual(self.client.get(path,headers=CAROL).json()["leaderboard"][0]["correct"],2)
        self.assertEqual(self.client.post(path+"/close",headers=BOB).status_code,404)
        self.assertEqual(self.client.post(path+"/close",headers=ALICE).status_code,200)
        self.assertEqual(self.client.post(path+"/submit",headers=CAROL,json=entry).status_code,409)
        self.assertEqual(self.client.delete(path,headers=BOB).status_code,404)
        self.assertEqual(self.client.delete(path,headers=ALICE).status_code,200)
        self.assertEqual(self.client.get(path,headers=BOB).status_code,404)
        with self.db.connection() as c:
            self.assertIsNone(self.db.run(c,"SELECT * FROM lab_submissions WHERE competition_id=?",(res.json()["id"],)).fetchone())

    def test_payload_validation_and_explicit_rights(self):
        base={"title":"Test","source":"Test source","license":"CC0","rows":[{"n":1}],"rights_confirmed":True}
        for change in ({"rights_confirmed":False},{"rows":[]},{"source":" "},{"title":" "},{"unknown":"value"}):
            self.assertEqual(self.client.post("/lab/datasets",headers=ALICE,json=dict(base,**change)).status_code,422)
        r=self.client.post("/lab/datasets",headers=ALICE,json=dict(base,rows=[{"text":"x"*(5*1024*1024)}]))
        self.assertEqual(r.status_code,413)
        self.assertEqual(self.client.post("/lab/notebooks",headers=ALICE,json={"title":"Overlong","cells":["x"*50001]}).status_code,422)

    def test_dataset_quota_is_owner_scoped_and_released_on_delete(self):
        body={"title":"Small","source":"Authored test","license":"CC0","rows":[{"x":1}],"rights_confirmed":True}
        ids=[]
        for _ in range(20):
            r=self.client.post("/lab/datasets",headers=ALICE,json=body)
            self.assertEqual(r.status_code,201,r.text)
            ids.append(r.json()["id"])
        self.assertEqual(self.client.post("/lab/datasets",headers=ALICE,json=body).status_code,409)
        self.assertEqual(self.client.post("/lab/datasets",headers=BOB,json=body).status_code,201)
        self.assertEqual(self.client.delete("/lab/datasets/"+ids[0],headers=ALICE).status_code,200)
        self.assertEqual(self.client.post("/lab/datasets",headers=ALICE,json=body).status_code,201)
