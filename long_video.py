"""Vídeo horizontal de YouTube, distinto del short vertical."""

import asyncio
import math
import subprocess
import tempfile
from functools import lru_cache
from pathlib import Path

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFilter

import app
import showcase
from long_geography import LONG_QUESTION_COUNT, LONG_TOPIC
from long_questions import long_questions


LONG_SIZE = (1920, 1080)
LONG_HOOK_SECONDS = 6.0
LONG_THINK_SECONDS = 5.0
LONG_ANSWER_SECONDS = 3.0
LONG_SUBSCRIBE_CUE = "Si os gusta este contenido, dale like y suscríbete."
LONG_SOURCE = "video-largo"


def long_hook_text(topic=LONG_TOPIC, difficulty="medio"):
    level = app.DIFFICULTY_LEVELS[difficulty].split()[0].lower()
    return f"¿Qué tal, chicos? En este vídeo habrán {LONG_QUESTION_COUNT} preguntas nivel {level}, de {topic}."


def shows_long_subscribe(index):
    return (index + 1) % 15 == 0


def tempo_to_fit(audio_seconds, target_seconds):
    usable = max(0.4, target_seconds - 0.2)
    if audio_seconds <= usable:
        return 1.0
    return audio_seconds / usable


def render_long_hook(hook_text, topic=LONG_TOPIC, progress=1.0, difficulty="medio"):
    return showcase.intro(topic, f"{LONG_QUESTION_COUNT} preguntas",
                          app.DIFFICULTY_LEVELS[difficulty], wide=True, progress=progress)


def render_long_question(question, index, total, answer_reveal=False, subscribe_prompt=False):
    return showcase.card(question.get("topic", LONG_TOPIC), question["question"],
                          question["options"], question["answer"], index, total,
                          answer_reveal, wide=True,
                          note=LONG_SUBSCRIBE_CUE if subscribe_prompt else "",
                          level="QuizLab")


def render_long_countdown_overlay(countdown):
    return showcase.clock(countdown, wide=True)


def encode_long_hook(hook_text, topic, output_path, audio_path, difficulty):
    frame_count = 60
    spoken = app.audio_duration(audio_path)
    tempo = tempo_to_fit(spoken, LONG_HOOK_SECONDS)
    with tempfile.TemporaryDirectory(prefix="quiz_long_hook_", dir=output_path.parent) as temporary_directory:
        frames_dir = Path(temporary_directory)
        for frame_index in range(frame_count):
            progress = frame_index / (frame_count - 1)
            render_long_hook(hook_text, topic, progress, difficulty).save(frames_dir / f"hook_{frame_index:02d}.png")
        app.run_ffmpeg([
            imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-framerate", "10",
            "-i", str(frames_dir / "hook_%02d.png"), "-i", str(audio_path),
            "-t", f"{LONG_HOOK_SECONDS:.3f}", "-vf", "fps=30,format=yuv420p", "-r", "30",
            "-c:v", "libx264", "-preset", "ultrafast", "-crf", "23", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-ac", "2",
            "-af", f"{app.atempo_filter(tempo)},apad,atrim=duration={LONG_HOOK_SECONDS:.3f}",
            str(output_path),
        ])


def encode_long_countdown(question_image, output_path, tick_path, audio_path):
    frame_rate = 30
    frame_count = int(frame_rate * LONG_THINK_SECONDS)
    background = tempfile.NamedTemporaryFile(prefix="quiz_long_count_", suffix=".png", delete=False,
                                            dir=output_path.parent)
    background_path = Path(background.name)
    background.close()
    question_image.save(background_path)
    spoken = app.audio_duration(audio_path)
    tempo = tempo_to_fit(spoken, LONG_THINK_SECONDS)
    command = [
        imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loop", "1", "-framerate", str(frame_rate),
        "-i", str(background_path), "-f", "rawvideo", "-pixel_format", "rgba",
        "-video_size", "1000x220", "-framerate", str(frame_rate), "-i", "-",
        "-i", str(audio_path), "-i", str(tick_path),
        "-filter_complex",
        "[0:v][1:v]overlay=460:830:shortest=1,format=yuv420p[v];"
        f"[2:a]{app.atempo_filter(tempo)},apad,atrim=duration=5,asetpts=N/SR/TB[voice];"
        "[3:a]volume=0.42[ticks];[voice][ticks]amix=inputs=2:duration=first:dropout_transition=0,alimiter=limit=0.95[aout]",
        "-map", "[v]", "-map", "[aout]", "-frames:v", str(frame_count), "-t", "5",
        "-r", "30", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "23",
        "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-ac", "2", "-shortest", str(output_path),
    ]
    error_output = tempfile.TemporaryFile(dir=output_path.parent)
    process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=error_output)
    try:
        for frame_index in range(frame_count):
            remaining = LONG_THINK_SECONDS * (frame_count - 1 - frame_index) / (frame_count - 1)
            process.stdin.write(render_long_countdown_overlay(remaining).tobytes())
        process.stdin.close()
        return_code = process.wait()
        error_output.seek(0)
        error_text = error_output.read().decode("utf-8", errors="replace")
        if return_code:
            raise RuntimeError(error_text[-1800:] or "FFmpeg no pudo completar la cuenta atrás del vídeo largo.")
    except Exception:
        if process.poll() is None:
            process.kill()
            process.wait()
        raise
    finally:
        error_output.close()
        background_path.unlink(missing_ok=True)


def build_long_video(job_id, difficulty, voice, topic=LONG_TOPIC):
    try:
        app.update_job(job_id, status="processing", progress=2, message=f"Preparando 50 preguntas de {topic}...")
        questions = long_questions(topic, difficulty)
        final_path = app.VIDEO_DIR / f"{job_id}.mp4"
        with tempfile.TemporaryDirectory(prefix=f"quiz_long_{job_id}_", dir=app.RENDER_DIR) as temporary_directory:
            work_dir = Path(temporary_directory)
            ticks = work_dir / "ticks.wav"
            chime = work_dir / "chime.wav"
            app.create_countdown_ticks(ticks)
            app.create_answer_chime(chime)
            hook_text = long_hook_text(topic, difficulty)
            hook_audio = work_dir / "hook.mp3"
            hook_segment = work_dir / "hook.mp4"
            app.update_job(job_id, progress=6, message="Grabando el gancho...")
            asyncio.run(app.synthesize(hook_text, hook_audio, voice))
            encode_long_hook(hook_text, topic, hook_segment, hook_audio, difficulty)
            segments = [hook_segment]
            cue_audio = work_dir / "subscribe.mp3"
            asyncio.run(app.synthesize(LONG_SUBSCRIBE_CUE, cue_audio, voice))
            cue_duration = app.audio_duration(cue_audio) + 0.35
            for index, question in enumerate(questions):
                subscribe = shows_long_subscribe(index)
                question_text = f"Pregunta {index + 1}. {question['question']}"
                answer_text = f"Correcta: {question['answer']}, {question['options'][question['answer']]}."
                question_audio = work_dir / f"q_{index:02d}.mp3"
                answer_audio = work_dir / f"a_{index:02d}.mp3"
                asyncio.run(app.synthesize_question_pair(question_text, question_audio, answer_text, answer_audio, voice))
                countdown_segment = work_dir / f"c_{index:02d}.mp4"
                encode_long_countdown(
                    render_long_question(question, index, LONG_QUESTION_COUNT),
                    countdown_segment,
                    ticks,
                    question_audio,
                )
                segments.append(countdown_segment)
                answer_image = work_dir / f"r_{index:02d}.png"
                render_long_question(
                    question, index, LONG_QUESTION_COUNT, answer_reveal=True,
                ).save(answer_image)
                answer_duration = LONG_ANSWER_SECONDS
                answer_tempo = tempo_to_fit(app.audio_duration(answer_audio), answer_duration)
                answer_segment = work_dir / f"ans_{index:02d}.mp4"
                app.encode_audio_scene(
                    answer_image, answer_audio, answer_segment, answer_duration,
                    tempo=answer_tempo, sound_effect_path=chime,
                )
                segments.append(answer_segment)
                if subscribe:
                    cue_image = work_dir / f"cue_{index}.png"
                    cue_segment = work_dir / f"cue_{index}.mp4"
                    render_long_question(
                        question, index, LONG_QUESTION_COUNT, answer_reveal=True, subscribe_prompt=True,
                    ).save(cue_image)
                    app.encode_audio_scene(cue_image, cue_audio, cue_segment, cue_duration)
                    segments.append(cue_segment)
                app.update_job(
                    job_id,
                    progress=8 + int(84 * (index + 1) / LONG_QUESTION_COUNT),
                    message=f"Renderizando pregunta {index + 1} de {LONG_QUESTION_COUNT}...",
                )
            app.update_job(job_id, progress=94, message="Uniendo el vídeo largo...")
            concat_file = work_dir / "segments.txt"
            concat_file.write_text("".join(f"file '{segment.as_posix()}'\n" for segment in segments), encoding="utf-8")
            app.run_ffmpeg([
                imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-f", "concat", "-safe", "0", "-i", str(concat_file),
                "-map", "0:v:0", "-map", "0:a:0", "-c", "copy", "-movflags", "+faststart", str(final_path),
            ])
        app.update_job(
            job_id, status="complete", progress=100, message="Vídeo largo listo",
            video_url=f"/videos/{job_id}.mp4", source=LONG_SOURCE,
            correct_answers=[question["options"][question["answer"]] for question in questions],
        )
    except Exception as error:
        app.update_job(job_id, status="error", message=f"No se pudo generar el vídeo largo: {error}")
