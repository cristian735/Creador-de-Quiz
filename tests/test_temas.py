import unittest
from unittest.mock import patch
import app
import temas
from long_questions import long_questions
from studio import settings
from studio_content import generate
from studio_render import frame
from tests.test_studio import BASE


class TemasTests(unittest.TestCase):
    def test_variable_banks(self):
        for topic in temas.GROUPS["Lógica y cálculo"]:
            with self.subTest(topic=topic):
                rows = temas.generate(topic, 50, "auto")
                used = {row["key"] for row in rows}
                self.assertEqual(len(used), 50)
                more = temas.generate(topic, 10, "facil", used)
                self.assertTrue(used.isdisjoint(row["key"] for row in more))

    def test_long_catalog(self):
        for topic in temas.TOPICS:
            for level in temas.LEVELS:
                with self.subTest(topic=topic,level=level):
                    rows = long_questions(topic,level)
                    self.assertEqual(len(rows),50)
                    self.assertEqual(len({q["question"] for q in rows}),50)
                    for q in rows:
                        self.assertEqual(len(set(q["options"].values())),4)
                        self.assertIn(q["answer"],q["options"])
                        if topic != temas.SURPRISE:
                            self.assertEqual(q["topic"],topic)

    def test_game_and_video(self):
        client = app.app.test_client()
        with patch.object(app,"load_question_history",return_value=set()), \
             patch.object(app,"save_question_history"), patch.object(app.threading,"Thread"):
            for topic in temas.TOPICS:
                data = dict(topic=topic,count=10)
                for style in ["clasico","verdadero"]:
                    result = client.post("/api/quiz",json=dict(data,style=style))
                    self.assertEqual(result.status_code,200)
                    qs = result.json["questions"]
                    self.assertEqual(len({q["key"] for q in qs}),10)
                    if topic==temas.SURPRISE:
                        self.assertEqual(len({q["topic"] for q in qs}),10)
                    else:
                        self.assertTrue(all(q["topic"]==topic for q in qs))
                for url in ("/api/generate","/api/generate-long"):
                    self.assertEqual(client.post(url,json=data).status_code,202)
                self.assertEqual(client.post("/api/quiz",json=dict(data,style="imagenes")).status_code,400)

    def test_studio_history(self):
        for topic in temas.TOPICS:
            c = settings(dict(BASE,topic=topic,count=10))
            rows = generate(c,set())
            used = {row["key"] for row in rows}
            self.assertEqual(len(used),10)
            other = generate(c,used)
            self.assertFalse(used.intersection(q["key"] for q in other))
            self.assertEqual(frame(c,rows,0,True).size,(1080,1920))
