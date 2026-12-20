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


@lru_cache(maxsize=8)
def make_long_background(index=0):
    accent = ((153, 28, 255), (193, 35, 255), (130, 45, 255), (220, 35, 232))[index % 4]
    image = Image.new("RGB", LONG_SIZE, (8, 3, 22))
    draw = ImageDraw.Draw(image)
    for y in range(LONG_SIZE[1]):
        ratio = y / (LONG_SIZE[1] - 1)
        color = tuple(round(10 + channel * (1 - ratio) * 0.35) for channel in (18, 6, 42))
        draw.line((0, y, LONG_SIZE[0], y), fill=color)
    glow = Image.new("RGBA", LONG_SIZE, (0, 0, 0, 0))
    glow_draw = ImageDraw.Draw(glow)
    glow_draw.ellipse((1180, -180, 2140, 620), fill=(*accent, 54))
    glow_draw.ellipse((-280, 620, 520, 1280), fill=(88, 18, 168, 70))
    glow = glow.filter(ImageFilter.GaussianBlur(46))
    image = Image.alpha_composite(image.convert("RGBA"), glow)
    marks = Image.new("RGBA", LONG_SIZE, (0, 0, 0, 0))
    marks_draw = ImageDraw.Draw(marks)
    for x, y, size, alpha in ((-20, 80, 150, 90), (1680, 40, 130, 80), (1760, 760, 120, 70), (-30, 820, 110, 64)):
        font = app.get_font(size)
        marks_draw.text((x, y), "?", font=font, fill=(*accent, alpha))
    image = Image.alpha_composite(image, marks.filter(ImageFilter.GaussianBlur(1)))
    return image.convert("RGB")


def _centered_text(draw, text, font, center, y, fill):
    bounds = draw.textbbox((0, 0), text, font=font)
    draw.text((center - (bounds[2] + bounds[0]) / 2, y - (bounds[3] + bounds[1]) / 2), text, font=font, fill=fill)


def render_long_hook(hook_text, topic=LONG_TOPIC, progress=1.0, difficulty="medio"):
    image = make_long_background(1).copy()
    draw = ImageDraw.Draw(image)
    badge = f"VÍDEO LARGO  ·  {topic.upper()}  ·  {app.DIFFICULTY_LEVELS[difficulty].split(' · ')[0].upper()}"
    badge_font = app.get_font(28)
    badge_width = draw.textbbox((0, 0), badge, font=badge_font)[2] + 72
    draw.rounded_rectangle((960 - badge_width / 2, 92, 960 + badge_width / 2, 164), radius=36, fill=(41, 12, 74), outline=(215, 79, 255), width=3)
    _centered_text(draw, badge, badge_font, 960, 128, (236, 206, 255))

    font = app.get_font(64)
    lines = app.wrap_text(draw, hook_text, font, 1500)
    while len(lines) > 4 and font.size > 42:
        font = app.get_font(font.size - 2)
        lines = app.wrap_text(draw, hook_text, font, 1500)
    top = 430 - (len(lines) * 108) // 2
    for line_index, line in enumerate(lines):
        bounds = draw.textbbox((0, 0), line, font=font)
        width = bounds[2] - bounds[0] + 72
        box_top = top + line_index * 108
        draw.rounded_rectangle((960 - width / 2, box_top, 960 + width / 2, box_top + 88), radius=18, fill=(40, 12, 71), outline=(107, 38, 150), width=2)
        _centered_text(draw, line, font, 960, box_top + 44, (255, 255, 255))

    draw.rounded_rectangle((360, 860, 1560, 896), radius=18, fill=(48, 20, 73))
    filled = int(1200 * min(1.0, max(0.0, progress)))
    if filled:
        draw.rounded_rectangle((360, 860, 360 + filled, 896), radius=18, fill=(205, 69, 255))
    _centered_text(draw, "50 PREGUNTAS  ·  COMENTA CUÁNTAS ACERTASTE", app.get_font(26), 960, 960, (214, 176, 255))
    return image


def render_long_question(question, index, total, answer_reveal=False, subscribe_prompt=False):
    image = make_long_background(index).copy()
    draw = ImageDraw.Draw(image)
    difficulty = app.DIFFICULTY_LEVELS[app.question_difficulty(question)].upper()
    draw.text((72, 36), f"{question['topic'].upper()}  /  {difficulty}", font=app.get_font(26), fill=(203, 127, 255))
    counter = f"PREGUNTA {index + 1:02d} / {total:02d}"
    counter_font = app.get_font(28)
    counter_width = draw.textbbox((0, 0), counter, font=counter_font)[2]
    draw.text((1848 - counter_width, 36), counter, font=counter_font, fill=(231, 211, 244))
    draw.rounded_rectangle((72, 92, 1848, 106), radius=7, fill=(62, 42, 77))
    draw.rounded_rectangle((72, 92, 72 + int(1776 * (index + 1) / max(total, 1)), 106), radius=7, fill=(196, 106, 255))

    question_font, lines, line_height = app.fit_video_text(draw, question["question"], 1680, 230, 58, line_gap=12)
    text_height = len(lines) * line_height + max(0, len(lines) - 1) * 12
    question_y = 168 + (230 - text_height) / 2
    for line in lines:
        bounds = draw.textbbox((0, 0), line, font=question_font)
        draw.text((960 - (bounds[2] - bounds[0]) / 2 - bounds[0], question_y - bounds[1]), line, font=question_font, fill=(246, 249, 246))
        question_y += line_height + 12

    card_w, card_h, gap = 864, 142, 24
    start_x, start_y = 84, 455
    colors = ((81, 185, 225), (243, 158, 95), (218, 112, 165), (144, 196, 118))
    for option_index, (letter, option_text) in enumerate(question["options"].items()):
        x = start_x + (option_index % 2) * (card_w + gap)
        y = start_y + (option_index // 2) * (card_h + gap)
        correct = answer_reveal and letter == question["answer"]
        wrong = answer_reveal and letter != question["answer"]
        color = colors[option_index]
        fill = (27, 119, 88) if correct else ((12, 7, 25) if wrong else (19, 10, 37))
        outline = (105, 235, 159) if correct else ((70, 43, 91) if wrong else color)
        draw.rounded_rectangle((x, y, x + card_w, y + card_h), radius=18, fill=fill, outline=outline, width=3)
        letter_fill = (31, 130, 88) if correct else (tuple(channel // 4 for channel in color) if not wrong else (36, 28, 45))
        draw.rounded_rectangle((x + 22, y + 36, x + 94, y + 106), radius=12, fill=letter_fill)
        _centered_text(draw, letter, app.get_font(36), x + 58, y + 71, (245, 255, 249) if correct else color)
        option_font, option_lines, option_line_height = app.fit_video_text(draw, option_text, 700, 100, 34, line_gap=6)
        line_y = y + (card_h - (len(option_lines) * option_line_height + (len(option_lines) - 1) * 6)) / 2
        for line in option_lines:
            bounds = draw.textbbox((0, 0), line, font=option_font)
            draw.text((x + 124 - bounds[0], line_y - bounds[1]), line, font=option_font, fill=(248, 255, 251) if correct else (225, 218, 235))
            line_y += option_line_height + 6

    if answer_reveal:
        label = f"RESPUESTA CORRECTA: {question['answer']}"
        label_font = app.get_font(32)
        label_width = draw.textbbox((0, 0), label, font=label_font)[2] + 64
        left = 960 - label_width / 2
        draw.rounded_rectangle((left, 812, left + label_width, 876), radius=32, fill=(22, 78, 58), outline=(105, 235, 159), width=2)
        _centered_text(draw, label, label_font, 960, 844, (160, 250, 196))
        if subscribe_prompt:
            cue = LONG_SUBSCRIBE_CUE.upper()
            cue_font = app.get_font(30)
            cue_width = draw.textbbox((0, 0), cue, font=cue_font)[2] + 64
            cue_left = 960 - cue_width / 2
            draw.rounded_rectangle((cue_left, 900, cue_left + cue_width, 968), radius=32, fill=(41, 12, 74), outline=(215, 79, 255), width=2)
            _centered_text(draw, cue, cue_font, 960, 934, (236, 206, 255))
    return image


def render_long_countdown_overlay(countdown):
    image = Image.new("RGBA", (1000, 220), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    _centered_text(draw, "TIEMPO PARA PENSAR", app.get_font(24), 500, 36, (204, 139, 255, 255))
    number = str(max(0, math.ceil(countdown)))
    draw.ellipse((456, 58, 544, 146), fill=(30, 11, 58, 238), outline=(139, 53, 191, 255), width=4)
    _centered_text(draw, number, app.get_font(48), 500, 102, (246, 249, 255, 255))
    draw.rounded_rectangle((80, 176, 920, 200), radius=12, fill=(48, 24, 72, 238))
    progress = min(1.0, max(0.0, (LONG_THINK_SECONDS - countdown) / LONG_THINK_SECONDS))
    if progress:
        draw.rounded_rectangle((80, 176, 80 + int(840 * progress), 200), radius=12, fill=(198, 68, 255, 255))
    return image


def encode_long_hook(hook_text, topic, output_path, audio_path, difficulty):
    frame_count = 60
    spoken = app.audio_duration(audio_path)
    tempo = tempo_to_fit(spoken, LONG_HOOK_SECONDS)
    with tempfile.TemporaryDirectory(prefix="quiz_long_hook_") as temporary_directory:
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
    background = tempfile.NamedTemporaryFile(prefix="quiz_long_count_", suffix=".png", delete=False)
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
    error_output = tempfile.TemporaryFile()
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
        with tempfile.TemporaryDirectory(prefix=f"quiz_long_{job_id}_") as temporary_directory:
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
