"""Real database and authenticated API integration for community publication."""
import os
import json
import tempfile
import unittest
from pathlib import Path
from fastapi.testclient import TestClient
from agents.api import create_app
from agents.store import Store

A={"Authorization":"Bearer "+"a"*40}
B={"Authorization":"Bearer "+"b"*40}
C={"Authorization":"Bearer "+"c"*40}


class CommunityTests(unittest.TestCase):
    def setUp(self):
        directory=tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        previous=os.environ.copy()
        self.addCleanup(lambda: (os.environ.clear(),os.environ.update(previous)))
        os.environ["KERALLM_USERS"]=json.dumps({"community-a":"a"*40,"community-b":"b"*40,"community-c":"c"*40})
        os.environ["RATE_LIMIT_FREE"]="1000"
        self.db=Store(os.environ.get("TEST_DATABASE_URL") or "sqlite:///"+str(Path(directory.name)/"community.db"))
        self.client=TestClient(create_app(self.db))
        self.client.__enter__()
        self.addCleanup(self.client.__exit__,None,None,None)
        with self.db.connection() as c:
            for table in ("lab_publication_votes","lab_replies","lab_publications","limits"):
                self.db.run(c,f"DELETE FROM {table} WHERE owner IN (?,?,?)",("community-a","community-b","community-c"))

    def post(self):
        body={"title":"മലയാളം","body":"നമസ്കാരം","display_name":"Reader","publish_confirmed":True}
        r=self.client.post("/lab/community/discussions",headers=A,json=body)
        self.assertEqual(r.status_code,201,r.text)
        return "/lab/community/discussions/"+r.json()["id"]

    def test_discussion_persistence_and_explicit_sharing(self):
        self.assertEqual(self.client.get("/lab/community/discussions").status_code,401)
        path=self.post()
        row=self.client.get(path,headers=B).json()
        self.assertEqual(row["body"],"നമസ്കാരം")
        self.assertFalse(row["is_owner"])
        self.assertNotIn("owner",row)
        self.assertEqual(self.client.delete(path,headers=B).status_code,404)
        with TestClient(create_app(Store(self.db.url))) as reopened:
            self.assertEqual(reopened.get(path,headers=A).json()["title"],"മലയാളം")
        self.assertEqual(self.client.delete(path,headers=A).status_code,200)
        self.assertEqual(self.client.get(path,headers=B).status_code,404)

    def test_unique_reversible_votes_and_replies(self):
        path=self.post()
        self.assertEqual(self.client.post(path+"/vote",headers=A,json={"active":True}).status_code,403)
        for _ in range(2):
            r=self.client.post(path+"/vote",headers=B,json={"active":True})
            self.assertEqual(r.json()["votes"],1)
        self.assertEqual(self.client.post(path+"/vote",headers=C,json={"active":True}).json()["votes"],2)
        self.assertEqual(self.client.post(path+"/vote",headers=B,json={"active":False}).json()["votes"],1)
        payload={"body":"നന്ദി","display_name":"B","publish_confirmed":True}
        self.assertEqual(self.client.post(path+"/replies",headers=B,json=dict(payload,publish_confirmed=False)).status_code,422)
        reply=self.client.post(path+"/replies",headers=B,json=payload)
        self.assertEqual(reply.status_code,201,reply.text)
        rp=path+"/replies/"+reply.json()["id"]
        self.assertEqual(self.client.get(path,headers=C).json()["replies"][0]["body"],"നന്ദി")
        self.assertEqual(self.client.delete(rp,headers=C).status_code,404)
        self.assertEqual(self.client.delete(rp,headers=B).status_code,200)
        self.assertEqual(self.client.get(path,headers=C).json()["reply_count"],0)
        self.assertEqual(self.client.post(path+"/replies",headers=B,json=payload).status_code,201)
        self.assertEqual(self.client.delete(path,headers=A).status_code,200)
        pid=path.rsplit("/",1)[1]
        with self.db.connection() as c:
            for table in ("lab_replies","lab_publication_votes"):
                self.assertIsNone(self.db.run(c,f"SELECT * FROM {table} WHERE publication_id=?",(pid,)).fetchone())

    def test_model_card_provenance_without_verification_claim(self):
        base={"title":"Authored example card","body":"No performance claim","display_name":"Reader","publish_confirmed":True,
              "artifact_url":"https://example.org/artifact","revision":"commit-or-tag","license":"Unverified self assertion"}
        for change in ({"artifact_url":"javascript:alert(1)"},{"artifact_url":"https://user:pass@example.org/"},{"artifact_url":"https://example.org/?token=secret"},{"publish_confirmed":False},{"revision":" "},{"score":100}):
            self.assertEqual(self.client.post("/lab/community/models",headers=A,json=dict(base,**change)).status_code,422)
        r=self.client.post("/lab/community/models",headers=A,json=base)
        self.assertEqual(r.status_code,201,r.text)
        item=self.client.get("/lab/community/models/"+r.json()["id"],headers=B).json()
        self.assertEqual(item["artifact_url"],base["artifact_url"])
        self.assertNotIn("verified",item)
        self.assertEqual(self.client.get("/lab/community/discussions/"+r.json()["id"],headers=B).status_code,404)
