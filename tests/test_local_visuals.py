import unittest
from unittest.mock import patch

import app
import quiz_content as content


class LocalVisualTests(unittest.TestCase):
    def test_entire_catalog_served_and_decoded(self):
        client = app.app.test_client()
        subjects = content.ANIMALS + content.PLACES + content.FLAGS
        self.assertEqual(len(content.LOCAL_URLS), len(subjects))
        for _, name, *_ in subjects:
            with self.subTest(subject=name):
                record = content.LOCAL_IMAGES[name]
                self.assertTrue(record["source"].startswith("https://commons.wikimedia.org/"))
                with client.get(record["url"]) as response:
                    self.assertEqual(response.status_code, 200)
                    self.assertTrue(response.mimetype.startswith("image/"))
                self.assertIsNotNone(app.video_image_from_metadata(record))
        self.assertIsNone(app.load_video_image("/static/quiz/../../app.py"))

    def test_visual_game_and_video_without_network(self):
        client = app.app.test_client()
        cases = [(style, "Biología") for style in app.VISUAL_STYLES]
        cases += [("imagenes", topic) for topic in app.TOPICS]
        with patch.object(content, "urlopen", side_effect=AssertionError), \
             patch.object(app, "urlopen", side_effect=AssertionError):
            for style, topic in cases:
                for level in app.DIFFICULTY_LEVELS:
                    with self.subTest(style=style, topic=topic, difficulty=level):
                        response = client.post("/api/quiz", json={
                            "style": style, "topic": topic, "count": 10, "difficulty": level,
                        })
                        self.assertEqual(response.status_code, 200)
                        questions = response.get_json()["questions"]
                        self.assertEqual(len(questions), 10)
                        for q in questions:
                            prepared, image, options = app.prepare_video_visuals(q, style)
                            self.assertEqual(prepared["question"], q["question"])
                            self.assertNotIn("pista", prepared["question"])
                            self.assertEqual(len(set(q["options"].values())), 4)
                            if style == "fotos" or (style == "banderas" and level == "dificil"):
                                self.assertIsNotNone(options)
                            if options:
                                self.assertEqual(set(options), set("ABCD"))
                                self.assertTrue(all(options.values()))
                            else:
                                self.assertIsNotNone(image)
