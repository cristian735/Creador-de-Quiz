import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import app
import studio
from studio_content import generate
from studio_render import frame, STYLES

BASE = dict(style="Órbita",lang="es",topic="mix",count=3,level="auto",options=3,
            music=False,sound=True,voice=False,motion="fade",images=True,font="sans",
            color="",bg="",seconds=3,hold=3)


class StudioTests(unittest.TestCase):
    def test_styles(self):
        for style in STYLES:
            c = studio.settings(dict(BASE,style=style,lang="en",font="serif",options=4))
            qs = generate(c,set())
            self.assertEqual(len(set(q["key"] for q in qs)),3)
            for i,q in enumerate(qs):
                self.assertEqual(q["options"].count(q["answer"]),1)
                self.assertEqual(frame(c,qs,i,True).size,(1080,1920))

    def test_export(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(studio,"CACHE",Path(tmp)):
            client = app.app.test_client()
            self.assertEqual(client.get("/studio").status_code,200)
            self.assertEqual(client.post("/studio/preview",json=dict(BASE,images=False)).status_code,400)
            result = client.post("/studio/preview",json=dict(BASE,count=1,topic="flags"))
            self.assertEqual(result.status_code,200,result.json)
            url = "/studio/"+result.json["id"]
            with client.get(url) as video:
                self.assertEqual(video.mimetype,"video/mp4")
            self.assertEqual(client.post(url,json={}).status_code,400)
            with client.post(url,json=dict(approved=True,audience="general")) as video:
                self.assertIn("attachment",video.headers["Content-Disposition"])
            with studio.history() as db:
                self.assertEqual(db.execute("SELECT id FROM used").fetchone()[0],result.json["questions"][0]["key"])
