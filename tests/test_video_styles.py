import unittest
from unittest.mock import patch

import app
import quiz_content
from PIL import Image


class VideoStylesTests(unittest.TestCase):
    def setUp(self):
        self.question = {
            "topic": "Historia",
            "question": "¿Pregunta?",
            "options": {"A": "Uno", "B": "Dos", "C": "Tres", "D": "Cuatro"},
            "answer": "A",
            "difficulty": "medio",
        }

    def test_true_false_has_two_renderable_options(self):
        with patch.object(app, "generate_questions", return_value=([self.question], "offline")):
            questions, _ = app.questions_for_style("verdadero", "Historia", 1)
        question = questions[0]
        self.assertEqual(question["options"], {"A": "Verdadero", "B": "Falso"})
        self.assertIn(question["answer"], ("A", "B"))
        app.render_question_card(question, 0, 3, answer_reveal=True)

    def test_visual_fallback_includes_clue_without_leaking_answer(self):
        question = {
            **self.question, "type": "banderas", "image": None,
            "question": "¿A qué país pertenece la bandera descrita?",
            "fallback": "Tres franjas verticales.",
        }
        prepared, image, options = app.prepare_video_visuals(question, "banderas")
        self.assertIn(question["fallback"], prepared["question"])
        self.assertIsNone(image)
        self.assertIsNone(options)
        app.render_question_card(prepared, 0, 3)

    def test_photo_options_fall_back_together_when_one_image_fails(self):
        question = {
            **self.question, "type": "fotos", "fallback": "Tiene rayas.",
            "option_images": {letter: {"url": letter} for letter in "ABCD"},
        }
        image = Image.new("RGB", (20, 20))
        with patch.object(app, "video_image_from_metadata", side_effect=[image, image, None, image]):
            prepared, main_image, options = app.prepare_video_visuals(question, "fotos")
        self.assertIn("Tiene rayas", prepared["question"])
        self.assertIsNone(main_image)
        self.assertIsNone(options)

    def test_photo_options_hide_names_until_reveal(self):
        images = {letter: Image.new("RGB", (20, 20)) for letter in "ABCD"}
        with patch.object(app.ImageDraw.ImageDraw, "text", autospec=True) as text:
            app.render_question_card(self.question, 0, 3, option_images=images)
        drawn = [call.args[2] for call in text.call_args_list if len(call.args) > 2]
        self.assertNotIn("Uno", drawn)
        self.assertIn("Opción A", drawn)
        with patch.object(app.ImageDraw.ImageDraw, "text", autospec=True) as text:
            app.render_question_card(self.question, 0, 3, answer_reveal=True, option_images=images)
        drawn = [call.args[2] for call in text.call_args_list if len(call.args) > 2]
        self.assertIn("Uno", drawn)

    def test_generation_endpoint_passes_style_and_forced_topic(self):
        client = app.app.test_client()
        with patch.object(app.threading, "Thread") as thread:
            response = client.post("/api/generate", json={
                "count": 3, "topic": "Historia", "style": "banderas", "difficulty": "facil",
            })
        self.assertEqual(response.status_code, 202)
        args = thread.call_args.kwargs["args"]
        self.assertEqual(args[1], "Geografía")
        self.assertEqual(args[-1], "banderas")
        thread.return_value.start.assert_called_once()
        self.assertEqual(client.post("/api/generate", json={"style": "invalido"}).status_code, 400)

    def test_flag_catalog_is_large_and_unique(self):
        names = []
        for level, flags in quiz_content.FLAGS_BY_DIFFICULTY.items():
            self.assertGreaterEqual(len(flags), 24, level)
            names.extend(flag[0] for flag in flags)
        self.assertEqual(len(names), len(set(names)))

    def _flag_images(self, page_titles=(), file_titles=()):
        images = {
            name.replace("_", " ").casefold(): {
                "url": "https://upload.wikimedia.org/wikipedia/commons/thumb/a/a.png",
                "source": "https://commons.wikimedia.org/wiki/File:A",
                "author": "Autor",
                "license": "Public domain",
                "license_url": "https://commons.wikimedia.org/wiki/File:A",
            }
            for name in file_titles
        }
        return {}, images

    def test_flag_difficulty_moves_images_between_question_and_answers(self):
        with patch("quiz_content.resolve_images", side_effect=self._flag_images):
            easy = quiz_content.build_flag_quiz(10, "facil")
            hard = quiz_content.build_flag_quiz(10, "dificil")
            mixed = []
            for _ in range(12):
                mixed.extend(quiz_content.build_flag_quiz(1, "medio"))
        self.assertTrue(all(question.get("image") and "option_images" not in question for question in easy))
        self.assertTrue(all(question["image_subject"] not in question["question"] for question in easy))
        self.assertTrue(all(question.get("option_images") and question["image"] is None for question in hard))
        self.assertTrue(all(question["image_subject"] in question["question"] for question in hard))
        self.assertTrue(any(question.get("image") for question in mixed))
        self.assertTrue(any(question.get("option_images") for question in mixed))
        hard_groups = {flag[0]: flag[3] for flag in quiz_content.FLAGS_BY_DIFFICULTY["dificil"]}
        for question in hard:
            names = list(question["options"].values())
            answer_name = question["options"][question["answer"]]
            same = [name for name in names if hard_groups[name] == hard_groups[answer_name]]
            if sum(group == hard_groups[answer_name] for group in hard_groups.values()) >= 4:
                self.assertGreaterEqual(len(same), 4)

    def test_flag_questions_fall_back_without_leaking_the_country(self):
        with patch("quiz_content.resolve_images", return_value=({}, {})):
            questions = quiz_content.build_flag_quiz(3, "dificil")
        for question in questions:
            self.assertNotIn("option_images", question)
            self.assertIsNone(question["image"])
            self.assertNotIn(question["image_subject"], question["question"])
            self.assertEqual(question["question"], "¿A qué país pertenece la bandera descrita?")

    def test_old_requests_default_to_classic(self):
        with patch.object(app.threading, "Thread") as thread:
            response = app.app.test_client().post("/api/generate", json={"topic": "Historia"})
        self.assertEqual(response.status_code, 202)
        self.assertEqual(thread.call_args.kwargs["args"][-1], "clasico")

    def test_all_formats_support_each_video_count(self):
        for style in app.QUIZ_STYLES:
            for count in (3, 5, 10):
                with self.subTest(style=style, count=count), \
                     patch("quiz_content.resolve_images", return_value=({}, {})), \
                     patch.object(app, "generate_questions", return_value=([self.question] * count, "offline")):
                    questions, _ = app.questions_for_style(style, "Historia", count, "facil")
                    self.assertEqual(len(questions), count)
                    for question in questions:
                        prepared, _, _ = app.prepare_video_visuals(question, style)
                        self.assertTrue(prepared["question"])
                        self.assertIn(prepared["answer"], prepared["options"])


if __name__ == "__main__":
    unittest.main()
