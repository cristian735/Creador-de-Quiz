from contextlib import ExitStack
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

import app


class ClassicNarrationTests(TestCase):
    def test_short_opens_with_timer_and_moves_hook_before_last_question(self):
        for count in (3, 5, 10):
            with self.subTest(count=count), ExitStack() as stack:
                stack.enter_context(patch.object(app.asyncio, "run", side_effect=lambda coro: coro.close()))
                for name in ("synthesize", "encode_hook_scene", "create_countdown_ticks",
                             "create_answer_chime", "render_question_card", "encode_audio_scene"):
                    stack.enter_context(patch.object(app, name))
                stack.enter_context(patch.object(app.showcase,"save_clock_frames"))
                stack.enter_context(patch.object(app,"audio_duration",return_value=2))
                voice = stack.enter_context(patch.object(app, "synthesize_question_pair"))
                timer = stack.enter_context(patch.object(app, "encode_countdown_scene"))
                def read_segments(command):
                    return Path(command[command.index("-i")+1]).read_text("utf8").splitlines()
                lines = []
                stack.enter_context(patch.object(app, "run_ffmpeg",side_effect=lambda cmd: lines.extend(read_segments(cmd))))
                app.build_video("timing_test",app.MATH_TOPIC,count,"es-ES-ElviraNeural")
                self.assertEqual(voice.call_args_list[0].args[0],"")
                self.assertIsNone(timer.call_args_list[0].kwargs["audio_path"])
                self.assertIsNotNone(timer.call_args_list[1].kwargs["audio_path"])
                self.assertEqual(len(lines),2*count+1)
                self.assertTrue(lines[0].endswith("countdown_00.mp4'"))
                self.assertTrue(lines[-3].endswith("hook.mp4'"))
                self.assertTrue(lines[-2].endswith(f"countdown_{count-1:02}.mp4'"))

    def test_without_voice_uses_no_network_speech(self):
        with ExitStack() as stack:
            for name in ("encode_hook_scene", "create_countdown_ticks","create_answer_chime",
                         "render_question_card", "encode_audio_scene","run_ffmpeg"):
                stack.enter_context(patch.object(app, name))
            stack.enter_context(patch.object(app.showcase,"save_clock_frames"))
            voice = stack.enter_context(patch.object(app.asyncio,"run"))
            timer = stack.enter_context(patch.object(app,"encode_countdown_scene"))
            status = stack.enter_context(patch.object(app, "update_job"))
            app.build_video("mute_test",app.MATH_TOPIC,3,"none")
            self.assertEqual(status.call_args.kwargs.get("status"),"complete",status.call_args)
            voice.assert_not_called()
            self.assertEqual([call.kwargs["audio_path"] for call in timer.call_args_list],[None]*3)

    def test_only_second_answer_has_subscription_prompt(self):
        with ExitStack() as stack:
            stack.enter_context(patch.object(app.asyncio, "run", side_effect=lambda coro: coro.close()))
            stack.enter_context(patch.object(app.showcase,"save_clock_frames"))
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
