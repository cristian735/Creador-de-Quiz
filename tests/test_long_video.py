import unittest
from unittest.mock import patch

import app
from long_questions import long_questions
from long_geography import BANKS, LONG_QUESTION_COUNT, geography_questions
from long_video import (
    LONG_ANSWER_SECONDS,
    LONG_HOOK_SECONDS,
    LONG_THINK_SECONDS,
    long_hook_text,
    render_long_hook,
    render_long_question,
    shows_long_subscribe,
    tempo_to_fit,
)


class LongVideoTests(unittest.TestCase):
    def test_each_level_has_fifty_unique_geography_questions(self):
        seen = set()
        for difficulty, pool in BANKS.items():
            self.assertEqual(len(pool), LONG_QUESTION_COUNT, difficulty)
            texts = [item["question"] for item in pool]
            self.assertEqual(len(texts), len(set(texts)), difficulty)
            for item in pool:
                options = [item["correct"], *item["wrongs"]]
                self.assertEqual(len(options), len(set(options)))
                self.assertNotIn(item["question"], seen)
                seen.add(item["question"])
            questions = geography_questions(difficulty)
            self.assertEqual(len(questions), 50)
            for question in questions:
                self.assertEqual(question["topic"], "Geografía")
                self.assertIn(question["options"][question["answer"]], [item["correct"] for item in pool])

    def test_hook_and_subscribe_schedule(self):
        self.assertEqual(
            long_hook_text(),
            "¿Qué tal, chicos? En este vídeo habrán 50 preguntas nivel medio, de Geografía.",
        )
        self.assertEqual(LONG_HOOK_SECONDS, 6.0)
        self.assertEqual(LONG_THINK_SECONDS, 5.0)
        self.assertEqual(LONG_ANSWER_SECONDS, 3.0)
        self.assertEqual([index for index in range(50) if shows_long_subscribe(index)], [14, 29, 44])
        self.assertEqual(tempo_to_fit(4.0, 6.0), 1.0)
        self.assertGreater(tempo_to_fit(8.0, 6.0), 1.0)

    def test_frames_are_landscape_and_hide_source_text(self):
        question = geography_questions("facil", 1)[0]
        hook = render_long_hook(long_hook_text(), difficulty="medio")
        card = render_long_question(question, 14, 50, answer_reveal=True, subscribe_prompt=True)
        self.assertEqual(hook.size, (1920, 1080))
        self.assertEqual(card.size, (1920, 1080))
        self.assertNotEqual(card.tobytes(), render_long_question(question, 0, 50).tobytes())

    def test_all_topics_and_levels(self):
        for topic in app.TOPICS:
            for level, label in app.DIFFICULTY_LEVELS.items():
                with self.subTest(topic=topic, level=level):
                    questions = long_questions(topic, level)
                    self.assertEqual(len(questions), 50)
                    self.assertEqual(len({q["question"] for q in questions}), 50)
                    self.assertIn(f"nivel {label.split()[0].lower()}, de {topic}", long_hook_text(topic, level))
                    for q in questions:
                        self.assertEqual(len(set(q["options"].values())), 4)
                        self.assertIn(q["answer"], q["options"])
                        self.assertEqual(app.question_difficulty(q), level)
                        if topic != "Mezcla general":
                            self.assertEqual(q["topic"], topic)

    def test_long_endpoint_accepts_supported_topics(self):
        client = app.app.test_client()
        with patch.object(app.threading, "Thread") as thread:
            response = client.post("/api/generate-long", json={"topic": "Historia", "difficulty": "dificil", "voice": "es-ES-AlvaroNeural"})
        self.assertEqual(response.status_code, 202)
        self.assertEqual(thread.call_args.kwargs["args"][1], "dificil")
        self.assertEqual(thread.call_args.kwargs["args"][3], "Historia")
        thread.return_value.start.assert_called_once()
        self.assertEqual(client.post("/api/generate-long", json={"topic": "Desconocido"}).status_code, 400)
