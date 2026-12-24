import io
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import app
import laboratory as lab
from short_content import questions, FORMATS
from short_engine import card, schedule, MODES


class LabTests(unittest.TestCase):
    def setUp(self):
        cache = tempfile.TemporaryDirectory(dir=app.RENDER_DIR)
        self.addCleanup(cache.cleanup)
        for obj,name,value in [(lab,"DIR",Path(cache.name)),(lab,"start",lambda:None)]:
            p = patch.object(obj,name,value)
            p.start()
            self.addCleanup(p.stop)
        self.c = app.app.test_client()
        self.form = {k:v[0] for k,v in lab.SELECT.items()}

    @patch.object(lab,"HOSTED",True)
    def test_separate_browsers(self):
        other = app.app.test_client()
        self.c.post("/lab/create",data=self.form)
        job = self.c.get("/lab/jobs").json[0]
        self.assertNotIn("owner",job)
        self.assertEqual(other.get("/lab/jobs").json,[])
        other.post("/lab/action/"+job["id"]+"/cancel")
        self.assertEqual(self.c.get("/lab/jobs").json[0]["status"],"cola")

    def test_week(self):
        response = self.c.post("/lab/create",data=dict(self.form,week="on"))
        self.assertEqual(response.status_code,200)
        batch = response.json["batch"]
        with lab.db() as db:
            rows = db.execute("SELECT * FROM jobs ORDER BY rowid").fetchall()
        self.assertEqual([r["day"] for r in rows],[i//3+1 for i in range(21)])
        keys = [q["key"] for r in rows for q in json.loads(r["questions"])]
        self.assertEqual(len(set(keys)),105)
        self.assertEqual(self.c.get("/lab/zip/"+batch).status_code,409)
        for action,status in [("cancel","cancelado"),("resume","cola")]:
            self.c.post("/lab/action/"+batch+"/"+action)
            self.assertEqual({j["status"] for j in self.c.get("/lab/jobs").json},{status})

    def test_formats(self):
        for fmt in FORMATS:
            for mode,(target,n) in MODES.items():
                c = dict(self.form,format=fmt,mode=mode)
                qs = questions(c,set())
                self.assertEqual(len(qs),n)
                for q in qs:
                    self.assertEqual(q["options"].count(q["answer"]),1)
                    self.assertEqual(len(set(q["options"])),len(q["options"]))
                if mode=="Dinámico":
                    for q in qs:
                        self.assertEqual(card(c,q,1,n,True).size,(1080,1920))
                timed = list(schedule(qs,mode,[(3,2)]*n))
                self.assertTrue(all(a>=90 and b>=60 for a,b in timed))

    def test_export_and_measure(self):
        r = self.c.post("/lab/create",data=dict(self.form,preview="on",mode="Express",format="Animal",music="on",sound="on"))
        lab.WORKER.acquire()
        lab.worker()
        job = self.c.get("/lab/jobs").json[0]
        self.assertEqual(job["status"],"listo",job["error"])
        key = job["id"]
        self.assertTrue(20<=job["duration"]<=25)
        self.c.post("/lab/action/"+key+"/approve")
        with self.c.get("/lab/zip/"+r.json["batch"]) as res:
            with zipfile.ZipFile(io.BytesIO(res.data)) as archive:
                self.assertIn("metadata.csv",archive.namelist())
                self.assertIsNone(archive.testzip())
        data = ("id,hours,vistas\n"+key+",24,100").encode()
        self.assertEqual(self.c.post("/lab/metrics",data={"csv":(io.BytesIO(data),"data.csv")}).status_code,200)
        self.assertEqual(self.c.get("/lab/jobs").json[0]["results"]["24"],{"vistas":100})
        self.c.post("/lab/action/"+key+"/experiment",data={"variable":"timer","value":"Anillo"})
        with lab.db() as db:
            self.assertEqual(db.execute("SELECT COUNT(DISTINCT questions) FROM jobs").fetchone()[0],1)
