import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import app
import studio
import studio_render
import temas
from studio_content import generate
from studio_render import frame, STYLES, timeline

BASE = dict(style="Órbita",lang="es",topic="mix",count=3,level="auto",options=3,
            music=False,sound=True,voice=False,motion="fade",images=True,font="sans",
            color="",bg="",seconds=3,hold=3)


class StudioTests(unittest.TestCase):
    def test_timeline(self):
        self.assertEqual(list(timeline(BASE)), [
            (0,False,3),(0,True,3),(1,False,3),(1,True,3),
            (-1,False,3),(2,False,3),(2,True,3),(3,False,2),
        ])
        self.assertEqual(list(timeline(dict(BASE,count=1))),[(0,False,3),(0,True,3),(1,False,2)])
        self.assertEqual(sum(s[2] for s in timeline(dict(BASE,seconds=5,hold=4))),32)

    def test_fixed_levels_in_spanish_banks(self):
        for topic in temas.TOPICS:
            for level in range(3):
                with self.subTest(topic=topic,level=level):
                    c = studio.settings(dict(BASE,topic=topic,level=str(level)))
                    qs = generate(c,set())
                    self.assertEqual([q["level"] for q in qs],[level]*3)

    def test_locked_draft_does_not_prevent_preview(self):
        def fake_render(c, qs, path):
            (path/"preview.mp4").write_bytes(b"preview")
            return 8
        with tempfile.TemporaryDirectory(dir=app.RENDER_DIR) as tmp, patch.object(studio,"CACHE",Path(tmp)):
            old = Path(tmp)/"playing.mp4"
            old.touch()
            os.utime(old,(1,1))
            with patch.object(Path,"unlink",side_effect=PermissionError("busy")), \
                    patch.object(studio,"render",side_effect=fake_render), \
                    self.assertLogs("studio",level="WARNING"):
                r = app.app.test_client().post("/studio/preview",json=dict(BASE,count=1))
            self.assertEqual(r.status_code,200,r.json)
            self.assertTrue(old.exists())
            studio.cleanup_drafts()
            self.assertFalse(old.exists())

    def test_ffmpeg_errors_have_context(self):
        for error, expected in [
            (subprocess.TimeoutExpired("ffmpeg",140), "pregunta 2"),
            (subprocess.CalledProcessError(1,"ffmpeg",stderr="No space left on device"),"espacio"),
            (FileNotFoundError(), "imageio-ffmpeg"),
        ]:
            with patch.object(studio_render.subprocess,"run",side_effect=error), \
                    patch.object(studio_render.logging.getLogger("studio_render"),"error"):
                with self.assertRaisesRegex(studio_render.RenderError,expected):
                    studio_render.run_ffmpeg([],Path.cwd(),"la pregunta 2",140)

    def test_studio_skips_opening_voice_and_transition(self):
        c = studio.settings(dict(BASE,count=2,voice=True))
        qs = generate(c,set())
        with tempfile.TemporaryDirectory(dir=app.RENDER_DIR) as tmp, \
                patch.object(studio_render,"save_clock_frames",return_value=Path("clock_%03d.png")), \
                patch.object(studio_render,"frame"), \
                patch.object(studio_render,"run_ffmpeg") as run, \
                patch.object(studio_render,"speak") as voice, \
                patch.object(studio_render.asyncio,"run",side_effect=lambda coro: coro.close()), \
                patch.object(studio_render,"probe",side_effect=lambda p:
                    (17,"1080x1920 30 fps Video: h264 Audio: aac") if p.suffix==".mp4" else (2,"")):
            studio_render.render(c,qs,Path(tmp))
        first = " ".join(run.call_args_list[0].args[0])
        self.assertNotIn("fade=in",first)
        self.assertNotIn("voice.mp3",first)
        self.assertIn("clock_%03d.png",first)
        self.assertEqual(voice.call_count,3)
        self.assertTrue(voice.call_args_list[0].args[0].startswith(qs[0]["answer"]+"."))

    def test_styles(self):
        for style in STYLES:
            c = studio.settings(dict(BASE,style=style,lang="en",font="serif",options=4))
            qs = generate(c,set())
            self.assertEqual(len(set(q["key"] for q in qs)),3)
            for i,q in enumerate(qs):
                self.assertEqual(q["options"].count(q["answer"]),1)
                self.assertEqual(frame(c,qs,i,True).size,(1080,1920))

    def test_export(self):
        with tempfile.TemporaryDirectory(dir=app.RENDER_DIR) as tmp, patch.object(studio,"CACHE",Path(tmp)):
            client = app.app.test_client()
            self.assertEqual(client.get("/studio").status_code,200)
            self.assertEqual(client.post("/studio/preview",json=dict(BASE,images=False)).status_code,400)
            result = client.post("/studio/preview",json=dict(BASE,count=1,topic="flags"))
            self.assertEqual(result.status_code,200,result.json)
            self.assertAlmostEqual(result.json["duration"],8,delta=.1)
            url = "/studio/"+result.json["id"]
            with client.get(url) as video:
                self.assertEqual(video.mimetype,"video/mp4")
            self.assertEqual(client.post(url,json={}).status_code,400)
            with client.post(url,json=dict(approved=True,audience="general")) as video:
                self.assertIn("attachment",video.headers["Content-Disposition"])
            with studio.history() as db:
                self.assertEqual(db.execute("SELECT id FROM used").fetchone()[0],result.json["questions"][0]["key"])
