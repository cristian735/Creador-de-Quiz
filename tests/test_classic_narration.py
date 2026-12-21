from contextlib import ExitStack
from unittest import TestCase
from unittest.mock import patch

import app


class ClassicNarrationTests(TestCase):
    def test_only_second_answer_has_subscription_prompt(self):
        with ExitStack() as stack:
            stack.enter_context(patch.object(app.asyncio, "run", side_effect=lambda coro: coro.close()))
            for name in ("synthesize", "render_hook_card", "encode_hook_scene",
                         "create_countdown_ticks", "create_answer_chime",
                         "render_question_card", "encode_audio_scene",
                         "encode_countdown_scene", "run_ffmpeg"):
                stack.enter_context(patch.object(app, name))
            stack.enter_context(patch.object(app, "audio_duration", return_value=2))
            voice = stack.enter_context(patch.object(app, "synthesize_question_pair"))
            status = stack.enter_context(patch.object(app, "update_job"))
            app.build_video("classic_test", app.MATH_TOPIC, 3, "es-ES-ElviraNeural")
            self.assertEqual(status.call_args.kwargs.get("status"), "complete", status.call_args)
            answers = [call.args[2] for call in voice.call_args_list]
            self.assertEqual(["suscríbete" in line for line in answers], [False, True, False])
