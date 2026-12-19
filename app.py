import asyncio
from functools import lru_cache
import json
import math
import os
import random
import re
import struct
import subprocess
import tempfile
import threading
import time
import uuid
import wave
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import edge_tts
import imageio_ffmpeg
from flask import Flask, jsonify, render_template, request, send_from_directory
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps


BASE_DIR = Path(__file__).resolve().parent
VIDEO_DIR = BASE_DIR / "static" / "videos"
QUESTIONS_FILE = BASE_DIR / "data" / "questions.json"
QUESTION_HISTORY_FILE = BASE_DIR / "data" / "question_history.json"
BACKGROUND_IMAGE_FILE = BASE_DIR / "static" / "quiz_background.png"
VIDEO_DIR.mkdir(parents=True, exist_ok=True)

app = Flask(__name__)
JOBS = {}
JOBS_LOCK = threading.Lock()
QUESTION_HISTORY_LOCK = threading.Lock()
TOPICS = ("Mezcla general", "Historia", "Geografía", "Biología", "Lengua")
HOOKS_BY_TOPIC = {
    "Mezcla general": ("¿Cuánto sabes sobre cultura general?",),
    "Historia": ("¿Cuánto sabes sobre el tema de historia?",),
    "Geografía": ("¿Cuánto sabes sobre el tema de geografía?",),
    "Biología": ("¿Cuánto sabes sobre el tema de biología?",),
    "Lengua": ("¿Cuánto sabes sobre el tema de lengua?",),
}
TOPIC_SUBTOPICS = {
    "Historia": ("monumentos históricos", "personajes olvidados", "inventos históricos", "civilizaciones antiguas", "guerras clave", "exploradores", "archivos y descubrimientos", "costumbres antiguas"),
    "Geografía": ("países poco conocidos", "ríos y lagos", "climas extremos", "islas singulares", "mapas y fronteras", "cordilleras", "ciudades portuarias", "desiertos y polos"),
    "Biología": ("animales marinos", "cuerpo humano", "ecosistemas", "microscopía", "plantas extraordinarias", "animales nocturnos", "biodiversidad", "genética básica"),
    "Lengua": ("palabras poco comunes", "literatura española", "signos de puntuación", "lenguas de España", "etimologías", "figuras literarias", "dialectos", "normas ortográficas"),
}
TOPIC_CONTENT_GUARDS = {
    "Historia": "No uses Geografía, Biología, Lengua ni preguntas generales fuera de hechos históricos.",
    "Geografía": "No uses Biología, Historia, Lengua ni astronomía. Todas las preguntas deben hablar de lugares, países, fronteras, paisajes, clima, población o recursos geográficos.",
    "Biología": "No uses Geografía, Historia, Lengua ni preguntas generales fuera de seres vivos, anatomía, ecología o procesos biológicos.",
    "Lengua": "No uses Geografía, Historia, Biología ni cultura general ajena a gramática, vocabulario, literatura o lenguas.",
}
SUBTOPICS = (
    "inventos accidentales", "animales marinos", "récords mundiales", "mitología griega",
    "gastronomía del mundo", "exploradores", "cuerpo humano", "arquitectura famosa",
    "música de los 80", "astronomía", "inventos que cambiaron la vida", "culturas antiguas",
    "parques naturales", "tradiciones y fiestas", "deportes poco conocidos", "cine clásico",
    "descubrimientos científicos", "lenguas del mundo", "misterios históricos", "civilizaciones fluviales",
    "arte moderno", "naturaleza extrema", "animales nocturnos", "personajes históricos olvidados",
    "mapas y fronteras curiosas", "fenómenos naturales", "tecnología cotidiana", "bibliotecas famosas",
    "islas singulares", "costumbres y símbolos nacionales",
)
LETTERS = ("A", "B", "C", "D")
FONT_PATHS = (
    Path("C:/Windows/Fonts/segoeui.ttf"),
    Path("C:/Windows/Fonts/arial.ttf"),
    Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
    Path("/System/Library/Fonts/Supplemental/Arial.ttf"),
)


def load_fallback_questions():
    with QUESTIONS_FILE.open("r", encoding="utf-8") as questions_file:
        return json.load(questions_file)


def question_key(question):
    normalized = question["question"].casefold()
    return re.sub(r"\W+", "", normalized, flags=re.UNICODE)


def load_question_history():
    try:
        with QUESTION_HISTORY_FILE.open("r", encoding="utf-8") as history_file:
            data = json.load(history_file)
    except (FileNotFoundError, json.JSONDecodeError):
        return set()
    used_questions = data.get("used_questions", []) if isinstance(data, dict) else []
    return {str(question) for question in used_questions}


def save_question_history(used_questions):
    temporary_path = QUESTION_HISTORY_FILE.with_suffix(".tmp")
    temporary_path.write_text(
        json.dumps({"used_questions": sorted(used_questions)}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    temporary_path.replace(QUESTION_HISTORY_FILE)


def choose_fresh_questions(preferred, topic, count, preferred_source):
    fallback_pool = load_fallback_questions()
    if topic == "Mezcla general":
        focused = fallback_pool
    else:
        focused = [question for question in fallback_pool if question["topic"] == topic]
    random.shuffle(focused)
    fallback_pool = validate_questions(focused, len(focused), topic=topic)
    fallback_keys = {question_key(question) for question in fallback_pool}

    with QUESTION_HISTORY_LOCK:
        used_questions = load_question_history()
        selected = []
        selected_keys = set()
        preferred_count = 0

        for question in preferred:
            key = question_key(question)
            question_topic = question.get("topic", topic)
            if (question_topic == topic or topic == "Mezcla general") and key not in used_questions and key not in selected_keys:
                selected.append(question)
                selected_keys.add(key)
                preferred_count += 1
                if len(selected) == count:
                    break

        for question in fallback_pool:
            if len(selected) == count:
                break
            key = question_key(question)
            if key not in used_questions and key not in selected_keys:
                selected.append(question)
                selected_keys.add(key)
                if len(selected) == count:
                    break

        if len(selected) < count:
            used_questions.difference_update(fallback_keys)
            for question in fallback_pool:
                key = question_key(question)
                if key not in used_questions and key not in selected_keys:
                    selected.append(question)
                    selected_keys.add(key)
                    if len(selected) == count:
                        break

        if len(selected) < count:
            raise ValueError("No hay suficientes preguntas para completar este quiz.")

        used_questions.update(selected_keys)
        save_question_history(used_questions)

    if preferred_count == count:
        source = preferred_source
    elif preferred_count:
        source = "mixed"
    else:
        source = "offline"
    return validate_questions(selected, count), source


def validate_questions(questions, requested_count, topic=None):
    if not isinstance(questions, list) or len(questions) < requested_count:
        raise ValueError("La generación no devolvió suficientes preguntas.")
    cleaned = []
    for question in questions[:requested_count]:
        if not isinstance(question, dict):
            raise ValueError("Formato de pregunta no válido.")
        text = str(question.get("question", "")).strip()
        options = question.get("options")
        answer = str(question.get("answer", "")).strip().upper()
        if not text or not isinstance(options, dict) or answer not in LETTERS:
            raise ValueError("Una pregunta no tiene enunciado, opciones o respuesta válidos.")
        normalized_options = {letter: str(options.get(letter, "")).strip() for letter in LETTERS}
        if any(not value for value in normalized_options.values()):
            raise ValueError("Cada pregunta debe incluir cuatro opciones.")
        cleaned.append({"topic": str(question.get("topic", topic or "Mezcla general")), "question": text, "options": normalized_options, "answer": answer})
    return cleaned


def fallback_questions(topic, count):
    questions, _ = choose_fresh_questions([], topic, count, "offline")
    return questions


def generate_questions(topic, count, subtopics=None, random_seed=None, answer_history=None):
    api_key = os.getenv("API_KEY", "").strip()
    if not api_key:
        return fallback_questions(topic, count), "offline"

    subtopics = subtopics or random.sample(list(TOPIC_SUBTOPICS.get(topic, SUBTOPICS)), 3)
    random_seed = random_seed or uuid.uuid4().hex[:12]
    answer_history = answer_history or []
    prompt = {
        "topic": topic,
        "level": "3º de ESO, cultura general adecuada para 14-15 años",
        "count": count,
        "random_seed": random_seed,
        "subtemas_aleatorios": subtopics,
        "instruccion_variedad": (
            f"PROHIBIDO hacer preguntas cliché o de nivel escolar básico (nada de capitales obvias, "
            f"planetas del sistema solar ni cuadros famosos). Genera preguntas de CULTURA GENERAL sobre "
            f"estos subtemas: {', '.join(subtopics)}. Sorprende al usuario con datos curiosos pero reales."
        ),
        "instruccion_historial": (
            f"NO uses ninguno de estos conceptos como respuesta ni en la pregunta: "
            f"{', '.join(answer_history) if answer_history else 'ninguno'}"
        ),
        "required_json_shape": {
            "questions": [
                {
                    "question": "Enunciado breve y claro en español",
                    "options": {"A": "...", "B": "...", "C": "...", "D": "..."},
                    "answer": "A",
                }
            ]
        },
    }
    payload = {
        "model": os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        "temperature": 0.8,
        "response_format": {"type": "json_object"},
        "messages": [
            {
                "role": "system",
                "content": (
                    f"Crea preguntas educativas correctas y variadas en español de España. "
                    f"Las preguntas deben pertenecer exclusivamente al tema '{topic}'. "
                    f"{TOPIC_CONTENT_GUARDS.get(topic, 'No mezcles el tema seleccionado con otras asignaturas.') } "
                    f"Devuelve únicamente un objeto JSON con la propiedad questions. Cada pregunta "
                    "debe tener exactamente cuatro opciones A-D y una respuesta correcta indicada "
                    "por su letra. Mantén cada pregunta concisa, idealmente con un máximo de 12 palabras. "
                    "No incluyas explicaciones ni contenido fuera del JSON."
                ),
            },
            {"role": "user", "content": json.dumps(prompt, ensure_ascii=False)},
        ],
    }
    api_request = Request(
        "https://api.openai.com/v1/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(api_request, timeout=60) as response:
            response_data = json.loads(response.read().decode("utf-8"))
        content = response_data["choices"][0]["message"]["content"]
        parsed = json.loads(content)
        questions = validate_questions(parsed.get("questions"), count, topic=topic)
        return choose_fresh_questions(questions, topic, count, "openai")
    except (HTTPError, URLError, TimeoutError, KeyError, TypeError, json.JSONDecodeError, ValueError):
        return fallback_questions(topic, count), "offline"


def update_job(job_id, **changes):
    with JOBS_LOCK:
        if job_id in JOBS:
            JOBS[job_id].update(changes)


def get_font(size):
    for font_path in FONT_PATHS:
        if font_path.exists():
            return ImageFont.truetype(str(font_path), size=size)
    return ImageFont.load_default()


def wrap_text(draw, text, font, max_width):
    lines = []
    current = ""
    for word in text.split():
        candidate = f"{current} {word}".strip()
        if current and draw.textbbox((0, 0), candidate, font=font)[2] > max_width:
            lines.append(current)
            current = word
        else:
            current = candidate
    if current:
        lines.append(current)
    return lines or [""]


def draw_centered_lines(draw, lines, font, center_x, top, fill, line_gap=12):
    y = top
    for line in lines:
        bounds = draw.textbbox((0, 0), line, font=font)
        line_height = bounds[3] - bounds[1]
        draw.text((center_x - (bounds[2] - bounds[0]) / 2, y), line, font=font, fill=fill)
        y += line_height + line_gap
    return y


@lru_cache(maxsize=5)
def make_background(index=0):
    if BACKGROUND_IMAGE_FILE.is_file():
        with Image.open(BACKGROUND_IMAGE_FILE) as background_file:
            return ImageOps.fit(
                background_file.convert("RGB"),
                (1080, 1920),
                method=Image.Resampling.LANCZOS,
                centering=(0.5, 0.5),
            )

    accent_palette = (
        (153, 28, 255),
        (193, 35, 255),
        (130, 45, 255),
        (220, 35, 232),
        (155, 55, 245),
    )
    accent = accent_palette[index % len(accent_palette)]
    stops = ((0.0, (4, 2, 15)), (0.42, (13, 3, 32)), (1.0, (3, 1, 13)))
    image = Image.new("RGB", (1080, 1920))
    draw = ImageDraw.Draw(image)
    for y in range(1920):
        ratio = y / 1919
        for stop_index in range(len(stops) - 1):
            start_ratio, start_color = stops[stop_index]
            end_ratio, end_color = stops[stop_index + 1]
            if ratio <= end_ratio:
                local_ratio = (ratio - start_ratio) / (end_ratio - start_ratio)
                color = tuple(
                    round(start_color[channel] * (1 - local_ratio) + end_color[channel] * local_ratio)
                    for channel in range(3)
                )
                break
        draw.line((0, y, 1080, y), fill=color)
    rays = Image.new("RGBA", image.size, (0, 0, 0, 0))
    ray_draw = ImageDraw.Draw(rays)
    focal = (795, 1010)
    for ray_index, x in enumerate(range(-520, 1600, 205)):
        ray_draw.polygon((focal, (x, 1920), (x + 82, 1920)), fill=(120, 10, 235, 13 if ray_index % 2 else 21))
    rays = rays.filter(ImageFilter.GaussianBlur(24))
    image = Image.alpha_composite(image.convert("RGBA"), rays)

    atmosphere = Image.new("RGBA", image.size, (0, 0, 0, 0))
    glow_draw = ImageDraw.Draw(atmosphere)
    glow_draw.ellipse((530, 420, 1320, 1200), fill=(104, 0, 235, 74))
    glow_draw.ellipse((-360, 50, 440, 780), fill=(103, 0, 225, 65))
    glow_draw.ellipse((-260, 1210, 510, 2070), fill=(119, 0, 245, 74))
    glow_draw.ellipse((700, 1420, 1390, 2100), fill=(115, 0, 220, 56))
    atmosphere = atmosphere.filter(ImageFilter.GaussianBlur(112))
    image = Image.alpha_composite(image, atmosphere)

    marks_glow = Image.new("RGBA", image.size, (0, 0, 0, 0))
    marks_glow_draw = ImageDraw.Draw(marks_glow)
    marks_detail = Image.new("RGBA", image.size, (0, 0, 0, 0))
    marks_draw = ImageDraw.Draw(marks_detail)
    marks = (
        (-72, 152, 250, 132),
        (948, 52, 250, 120),
        (-48, 705, 195, 106),
        (942, 780, 185, 102),
        (-42, 1385, 180, 110),
        (930, 1370, 190, 118),
        (-28, 1635, 135, 112),
        (920, 1615, 150, 100),
    )
    for x, y, size, alpha in marks:
        font = get_font(size)
        marks_glow_draw.text((x, y), "?", font=font, fill=(*accent, alpha), stroke_width=4, stroke_fill=(224, 66, 255, alpha))
        marks_draw.text((x + 5, y + 9), "?", font=font, fill=(12, 2, 27, 180), stroke_width=3, stroke_fill=(30, 5, 57, 210))
        marks_draw.text((x, y), "?", font=font, fill=(*accent, min(190, alpha + 25)), stroke_width=3, stroke_fill=(224, 74, 255, min(235, alpha + 55)))
    marks_glow = marks_glow.filter(ImageFilter.GaussianBlur(30))
    image = Image.alpha_composite(image, marks_glow)
    image = Image.alpha_composite(image, marks_detail)

    circuitry_glow = Image.new("RGBA", image.size, (0, 0, 0, 0))
    circuit_paths = (
        ((-20, 190), (110, 60), (248, 60), (310, 0)),
        ((225, 0), (155, 72), (84, 72), (0, 156)),
        ((717, 0), (655, 66), (788, 66), (853, 0), (1090, 0)),
        ((-20, 1510), (85, 1405), (180, 1405)),
        ((-20, 1640), (86, 1534), (182, 1534), (264, 1452)),
        ((-20, 1868), (91, 1757), (264, 1757), (360, 1661)),
        ((904, 1450), (1006, 1552), (1090, 1552)),
        ((820, 1740), (918, 1838), (1090, 1838)),
    )
    circuit_draw = ImageDraw.Draw(circuitry_glow)
    for path in circuit_paths:
        circuit_draw.line(path, fill=(169, 19, 255, 170), width=13, joint="curve")
    circuitry_glow = circuitry_glow.filter(ImageFilter.GaussianBlur(22))
    image = Image.alpha_composite(image, circuitry_glow)

    details = Image.new("RGBA", image.size, (0, 0, 0, 0))
    detail_draw = ImageDraw.Draw(details)
    for path in circuit_paths:
        detail_draw.line(path, fill=(190, 44, 255, 205), width=3, joint="curve")
    detail_draw.line(((95, 74), (166, 3), (323, 3)), fill=(242, 68, 255, 245), width=5, joint="curve")
    detail_draw.line(((725, 117), (790, 53), (959, 53)), fill=(242, 68, 255, 245), width=5, joint="curve")
    for center_x, center_y, radius in ((50, 365, 18), (1016, 490, 20), (68, 1040, 24), (1010, 1320, 26), (50, 1775, 24), (1000, 1770, 22)):
        diamond = ((center_x, center_y - radius), (center_x + radius, center_y), (center_x, center_y + radius), (center_x - radius, center_y), (center_x, center_y - radius))
        detail_draw.line(diamond, fill=(151, 34, 255, 210), width=3)
    for origin_x, origin_y, rows, columns in ((14, 430, 4, 6), (914, 520, 4, 6), (12, 1420, 5, 6), (910, 1600, 5, 6)):
        for row in range(rows):
            for column in range(columns):
                alpha = 118 if (row + column + index) % 3 == 0 else 56
                x = origin_x + column * 27
                y = origin_y + row * 27
                detail_draw.ellipse((x, y, x + 5, y + 5), fill=(153, 32, 255, alpha))
    image = Image.alpha_composite(image, details)

    vignette = Image.new("RGBA", image.size, (0, 0, 0, 0))
    vignette_draw = ImageDraw.Draw(vignette)
    vignette_draw.rectangle((0, 0, 1079, 1919), outline=(0, 0, 0, 78), width=95)
    vignette = vignette.filter(ImageFilter.GaussianBlur(68))
    return Image.alpha_composite(image, vignette).convert("RGB")


def render_hook_card(hook_text, topic="Mezcla general", animation_progress=1.0):
    image = make_background(1).copy()
    draw = ImageDraw.Draw(image)
    accent = (193, 35, 255)

    draw.rounded_rectangle((82, 82, 998, 88), radius=3, fill=(54, 25, 83))
    draw.rounded_rectangle((82, 82, 675, 88), radius=3, fill=accent)

    badge_font = get_font(24)
    badge_text = f"RETO · {topic.upper()}"
    badge_width = draw.textbbox((0, 0), badge_text, font=badge_font)[2] + 60
    draw.rounded_rectangle((540 - badge_width // 2, 190, 540 + badge_width // 2, 258), radius=34, fill=(41, 12, 74), outline=(215, 79, 255), width=3)
    draw.text((540 - (draw.textbbox((0, 0), badge_text, font=badge_font)[2]) // 2, 214), badge_text, font=badge_font, fill=(236, 206, 255))

    draw.rounded_rectangle((72, 390, 1008, 1260), radius=54, fill=(9, 5, 27), outline=(118, 45, 168), width=4)
    draw.rounded_rectangle((92, 410, 988, 1240), radius=44, fill=(18, 7, 42), outline=(72, 28, 104), width=2)

    for offset in (-1, 1):
        draw.line((540 - 320 * (1 if offset == 1 else -1), 430, 540 - 260 * (1 if offset == 1 else -1), 430), fill=(191, 65, 255), width=4)

    hook_font = get_font(74)
    hook_lines = wrap_text(draw, hook_text, hook_font, 820)
    while len(hook_lines) > 4 and hook_font.size > 48:
        hook_font = get_font(hook_font.size - 2)
        hook_lines = wrap_text(draw, hook_text, hook_font, 820)

    line_metrics = []
    for line in hook_lines:
        bounds = draw.textbbox((0, 0), line, font=hook_font)
        line_metrics.append((line, bounds[2] - bounds[0], bounds[3] - bounds[1]))

    line_gap = 28
    text_height = sum(height for _, _, height in line_metrics) + line_gap * max(0, len(line_metrics) - 1)
    y = 650 - text_height // 2

    for line_index, (line, line_width, line_height) in enumerate(line_metrics):
        line_y = y if line_index == 0 else y + line_height + line_gap + 20
        box_left = 540 - line_width // 2 - 22
        box_right = 540 + line_width // 2 + 22
        box_top = line_y - 18
        box_bottom = line_y + line_height + 20
        box_width = box_right - box_left
        box_height = box_bottom - box_top
        draw.rounded_rectangle((box_left, box_top, box_right, box_bottom), radius=16, fill=(40, 12, 71), outline=(107, 38, 150), width=2)

        text_bounds = draw.textbbox((0, 0), line, font=hook_font)
        text_width = text_bounds[2] - text_bounds[0]
        text_height_in_box = text_bounds[3] - text_bounds[1]
        text_x = box_left + (box_width - text_width) // 2 - text_bounds[0]
        text_y = box_top + (box_height - text_height_in_box) // 2 - text_bounds[1]
        draw.text((text_x, text_y), line, font=hook_font, fill=(255, 255, 255), stroke_width=2, stroke_fill=(39, 10, 65))

    timer_width = 780
    draw.rounded_rectangle((150, 1125, 150 + timer_width, 1161), radius=18, fill=(48, 20, 73))
    draw.rounded_rectangle((150, 1125, 150 + int(timer_width * 0.68), 1161), radius=18, fill=(205, 69, 255))

    for number, cx in enumerate((310, 540, 770), start=1):
        pulse_phase = max(0.0, 1.0 - abs(animation_progress - number / 3.0) * 4.0)
        pulse_radius = int(58 + pulse_phase * 8)
        draw.ellipse((cx - pulse_radius, 988 - pulse_radius, cx + pulse_radius, 988 + pulse_radius), fill=(30, 11, 58), outline=(139, 53, 191), width=3)
        number_font = get_font(42)
        number_label = str(number)
        number_bounds = draw.textbbox((0, 0), number_label, font=number_font)
        number_width = number_bounds[2] - number_bounds[0]
        number_height = number_bounds[3] - number_bounds[1]
        oval_left = cx - pulse_radius
        oval_top = 988 - pulse_radius
        oval_width = pulse_radius * 2
        oval_height = pulse_radius * 2
        number_x = oval_left + (oval_width - number_width) // 2 - number_bounds[0]
        number_y = oval_top + (oval_height - number_height) // 2 - number_bounds[1]
        draw.text((number_x, number_y), number_label, font=number_font, fill=(236, 195, 255))

    scan_x = int(72 + 936 * min(1.0, animation_progress))
    overlay = Image.new("RGBA", image.size, (0, 0, 0, 0))
    overlay_draw = ImageDraw.Draw(overlay)
    overlay_draw.rectangle((max(72, scan_x - 18), 390, min(1008, scan_x + 18), 1260), fill=(225, 92, 255, 42))
    image = Image.alpha_composite(image.convert("RGBA"), overlay).convert("RGB")

    return image


def render_question_card(question, index, total, countdown=None, answer_reveal=False):
    image = make_background(index).copy()
    draw = ImageDraw.Draw(image)
    accent = (
        (153, 28, 255),
        (193, 35, 255),
        (130, 45, 255),
        (220, 35, 232),
        (155, 55, 245),
    )[index % 5]
    muted = (204, 185, 225)
    question_topic = str(question.get("topic", "Mezcla general"))
    draw.text((82, 92), "CULTURA GENERAL  /  3º ESO", font=get_font(25), fill=(203, 127, 255))
    topic_font = get_font(22)
    topic_label = question_topic.upper()
    topic_width = draw.textbbox((0, 0), topic_label, font=topic_font)[2] + 44
    draw.rounded_rectangle((82, 132, 82 + topic_width, 178), radius=23, fill=(58, 27, 84), outline=(121, 65, 157), width=2)
    draw.text((104, 139), topic_label, font=topic_font, fill=(230, 194, 255))
    question_counter = f"PREGUNTA {index + 1:02d} / {total:02d}"
    counter_font = get_font(28)
    counter_width = draw.textbbox((0, 0), question_counter, font=counter_font)[2] + 38
    draw.rounded_rectangle((82, 190, 82 + counter_width, 232), radius=21, fill=(40, 18, 61), outline=(103, 57, 137), width=2)
    draw.text((101, 199), question_counter, font=counter_font, fill=(231, 211, 244))

    question_font = get_font(58)
    question_lines = wrap_text(draw, question["question"], question_font, 900)
    while len(question_lines) > 4 and question_font.size > 44:
        question_font = get_font(question_font.size - 2)
        question_lines = wrap_text(draw, question["question"], question_font, 900)
    draw_centered_lines(draw, question_lines, question_font, 540, 285, (246, 249, 246), line_gap=18)

    card_width, card_height, gap_y = 916, 168, 22
    start_x, start_y = 82, 655
    for option_index, letter in enumerate(LETTERS):
        x = start_x
        y = start_y + option_index * (card_height + gap_y)
        is_correct = answer_reveal and letter == question["answer"]
        is_wrong = answer_reveal and letter != question["answer"]
        fill = (27, 119, 88) if is_correct else ((12, 7, 25) if is_wrong else (19, 10, 37))
        outline = (105, 235, 159) if is_correct else ((70, 43, 91) if is_wrong else (82, 49, 119))
        shadow = (7, 3, 17) if not is_correct else (15, 59, 43)
        draw.rounded_rectangle((x + 3, y + 6, x + card_width + 3, y + card_height + 6), radius=18, fill=shadow)
        draw.rounded_rectangle((x, y, x + card_width, y + card_height), radius=18, fill=fill, outline=outline, width=2)
        draw.rounded_rectangle((x + 2, y + 18, x + 8, y + card_height - 18), radius=3, fill=(105, 235, 159) if is_correct else ((82, 49, 119) if not is_wrong else (92, 70, 105)))
        letter_fill = (31, 130, 88) if is_correct else ((48, 22, 77) if not is_wrong else (36, 28, 45))
        draw.rounded_rectangle((x + 25, y + 45, x + 99, y + 119), radius=13, fill=letter_fill)
        draw.text((x + 49, y + 59), letter, font=get_font(33), fill=(220, 181, 255) if not is_wrong else (150, 130, 163))
        if is_correct:
            status_width = 170
            draw.rounded_rectangle((x + card_width - status_width - 26, y + 20, x + card_width - 26, y + 62), radius=21, fill=(52, 183, 118))
            draw.text((x + card_width - status_width - 2, y + 28), "CORRECTA", font=get_font(20), fill=(242, 255, 248))
        option_text = question["options"][letter]
        option_font = get_font(35)
        option_lines = wrap_text(draw, option_text, option_font, card_width - 155)
        if len(option_lines) > 2:
            option_font = get_font(31)
            option_lines = wrap_text(draw, option_text, option_font, card_width - 155)
        text_height = sum(draw.textbbox((0, 0), line, font=option_font)[3] for line in option_lines) + (len(option_lines) - 1) * 5
        line_y = y + (card_height - text_height) / 2 - 3
        for line in option_lines:
            draw.text((x + 130, line_y), line, font=option_font, fill=(248, 255, 251) if is_correct else ((225, 218, 235) if not is_wrong else (132, 119, 145)))
            line_y += draw.textbbox((0, 0), line, font=option_font)[3] + 5

    if countdown is not None:
        draw.text((82, 1550), "TIEMPO PARA PENSAR", font=get_font(24), fill=(204, 139, 255))
        number = str(countdown)
        number_font = get_font(92)
        number_bounds = draw.textbbox((0, 0), number, font=number_font)
        draw.text((540 - (number_bounds[2] - number_bounds[0]) / 2, 1588), number, font=number_font, fill=(246, 249, 246))
        draw.rounded_rectangle((140, 1800, 940, 1820), radius=10, fill=(48, 24, 72))
        elapsed = 5 - countdown
        if elapsed:
            draw.rounded_rectangle(
                (140, 1800, 140 + int(800 * elapsed / 5), 1820), radius=10, fill=(198, 68, 255)
            )
    elif answer_reveal:
        label = f"RESPUESTA: {question['answer']}"
        label_font = get_font(34)
        label_width = draw.textbbox((0, 0), label, font=label_font)[2]
        draw.text(((1080 - label_width) / 2, 1545), label, font=label_font, fill=(135, 245, 177))

    return image


def render_countdown_frame(question_image, countdown):
    image = question_image.copy()
    draw = ImageDraw.Draw(image)
    draw.text((82, 1550), "TIEMPO PARA PENSAR", font=get_font(24), fill=(122, 224, 197))
    number = str(max(0, math.ceil(countdown)))
    number_font = get_font(92)
    number_bounds = draw.textbbox((0, 0), number, font=number_font)
    draw.text((540 - (number_bounds[2] - number_bounds[0]) / 2, 1588), number, font=number_font, fill=(246, 249, 246))
    draw.rounded_rectangle((140, 1800, 940, 1820), radius=10, fill=(38, 72, 81))
    progress = min(1.0, max(0.0, (5.0 - countdown) / 5.0))
    progress_width = int(800 * progress)
    if progress_width:
        draw.rounded_rectangle(
            (140, 1800, 140 + progress_width, 1820), radius=10, fill=(116, 226, 193)
        )
    return image


def run_ffmpeg(command):
    result = subprocess.run(command, capture_output=True, text=True, check=False)
    if result.returncode:
        raise RuntimeError(result.stderr[-1800:] or "FFmpeg no pudo completar el render.")


def audio_duration(audio_path):
    probe = [imageio_ffmpeg.get_ffmpeg_exe(), "-i", str(audio_path), "-f", "null", "-"]
    result = subprocess.run(probe, capture_output=True, text=True, check=False)
    match = re.search(r"Duration: (\d+):(\d+):(\d+(?:\.\d+)?)", result.stderr)
    if not match:
        raise RuntimeError("No se pudo determinar la duración de la locución.")
    hours, minutes, seconds = match.groups()
    return int(hours) * 3600 + int(minutes) * 60 + float(seconds)


async def synthesize(text, output_path, voice):
    await edge_tts.Communicate(text, voice).save(str(output_path))


def write_wave(path, samples, sample_rate=44100):
    with wave.open(str(path), "wb") as audio_file:
        audio_file.setnchannels(1)
        audio_file.setsampwidth(2)
        audio_file.setframerate(sample_rate)
        audio_file.writeframes(b"".join(struct.pack("<h", sample) for sample in samples))


def create_countdown_ticks(path):
    sample_rate = 44100
    samples = [0] * (sample_rate * 5)
    for tick_index in range(5):
        start = int((tick_index + 0.08) * sample_rate)
        duration = int(0.12 * sample_rate)
        frequency = 1450 + tick_index * 130
        for offset in range(duration):
            time_seconds = offset / sample_rate
            envelope = math.exp(-34 * time_seconds)
            click = math.sin(2 * math.pi * frequency * time_seconds)
            overtone = 0.24 * math.sin(2 * math.pi * frequency * 1.72 * time_seconds)
            value = int(14500 * envelope * (click + overtone))
            samples[start + offset] = max(-32768, min(32767, value))
    write_wave(path, samples, sample_rate)


def create_answer_chime(path):
    sample_rate = 44100
    samples = []
    for frame in range(int(0.48 * sample_rate)):
        time_seconds = frame / sample_rate
        first_envelope = math.exp(-7 * time_seconds)
        second_time = time_seconds - 0.075
        second_envelope = math.exp(-9 * second_time) if second_time > 0 else 0
        tone = 0.55 * first_envelope * math.sin(2 * math.pi * 1046.5 * time_seconds)
        tone += 0.4 * second_envelope * math.sin(2 * math.pi * 1568 * second_time)
        samples.append(int(12500 * tone))
    write_wave(path, samples, sample_rate)


def atempo_filter(tempo):
    filters = []
    while tempo > 2.0:
        filters.append("atempo=2.0")
        tempo /= 2.0
    while tempo < 0.5:
        filters.append("atempo=0.5")
        tempo /= 0.5
    filters.append(f"atempo={tempo:.2f}")
    return ",".join(filters)


def encode_hook_scene(hook_text, topic, output_path, audio_path):
    frame_rate = 30
    frame_count = int(frame_rate * 3.5)
    command = [
        imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-f", "rawvideo", "-pixel_format", "rgb24",
        "-video_size", "1080x1920", "-framerate", str(frame_rate), "-i", "-",
        "-i", str(audio_path), "-frames:v", str(frame_count), "-r", "30", "-t", "3.5",
        "-c:v", "libx264", "-preset", "ultrafast", "-crf", "23", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "160k", "-af", "apad,atrim=duration=3.5", str(output_path),
    ]
    error_output = tempfile.TemporaryFile()
    process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=error_output)
    try:
        for frame_index in range(frame_count):
            if process.poll() is not None:
                error_output.seek(0)
                error_text = error_output.read().decode("utf-8", errors="replace")
                raise RuntimeError(error_text[-1800:] or "FFmpeg cerró antes de recibir todos los frames.")
            progress = frame_index / max(1, frame_count - 1)
            frame = render_hook_card(hook_text, topic, progress)
            try:
                process.stdin.write(frame.tobytes())
            except (BrokenPipeError, OSError) as pipe_error:
                process.wait()
                error_output.seek(0)
                error_text = error_output.read().decode("utf-8", errors="replace")
                raise RuntimeError(error_text[-1800:] or str(pipe_error))
        process.stdin.close()
        return_code = process.wait()
        error_output.seek(0)
        error_text = error_output.read().decode("utf-8", errors="replace")
        if return_code:
            raise RuntimeError(error_text[-1800:] or "FFmpeg no pudo completar el gancho.")
    except Exception:
        if process.poll() is None:
            process.kill()
            process.wait()
        raise
    finally:
        error_output.close()


def encode_audio_scene(image_path, audio_path, output_path, duration, tempo=1.0, sound_effect_path=None):
    command = [
        imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loop", "1", "-framerate", "30", "-i", str(image_path),
        "-i", str(audio_path),
    ]
    if sound_effect_path is not None:
        command.extend(["-i", str(sound_effect_path)])
    command.extend([
        "-t", f"{duration:.3f}", "-vf", "format=yuv420p", "-r", "30",
        "-c:v", "libx264", "-preset", "ultrafast", "-crf", "23", "-c:a", "aac", "-b:a", "160k",
    ])
    voice_filter = f"{atempo_filter(tempo)},apad,atrim=duration={duration:.3f},asetpts=N/SR/TB"
    if sound_effect_path is None:
        command.extend(["-af", voice_filter])
    else:
        command.extend([
            "-filter_complex",
            f"[1:a]{voice_filter}[voice];[2:a]volume=0.34[sfx];"
            "[voice][sfx]amix=inputs=2:duration=first:dropout_transition=0,alimiter=limit=0.95[aout]",
            "-map", "0:v:0", "-map", "[aout]",
        ])
    command.extend(["-shortest", str(output_path)])
    run_ffmpeg(command)


def encode_countdown_scene(question_image, output_path, tick_path, audio_path=None, audio_tempo=1.0):
    frame_rate = 30
    frame_count = frame_rate * 5
    command = [
        imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-f", "rawvideo", "-pixel_format", "rgb24",
        "-video_size", "1080x1920", "-framerate", str(frame_rate), "-i", "-",
    ]
    if audio_path is None:
        command.extend(["-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo"])
    else:
        command.extend(["-i", str(audio_path)])
    command.extend(["-i", str(tick_path)])
    command.extend([
        "-frames:v", str(frame_count), "-vf", "format=yuv420p",
        "-r", "30", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "23", "-c:a", "aac", "-b:a", "96k",
        "-filter_complex",
    ])
    voice_filter = f"{atempo_filter(audio_tempo)},apad,atrim=duration=5,asetpts=N/SR/TB"
    command.extend([
        f"[1:a]{voice_filter}[voice];[2:a]volume=0.42[ticks];"
        "[voice][ticks]amix=inputs=2:duration=first:dropout_transition=0,alimiter=limit=0.95[aout]",
        "-map", "0:v:0", "-map", "[aout]",
    ])
    command.extend(["-shortest", str(output_path)])
    error_output = tempfile.TemporaryFile()
    process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=error_output)
    try:
        for frame_index in range(frame_count):
            remaining = 5.0 * (frame_count - 1 - frame_index) / (frame_count - 1)
            frame = render_countdown_frame(question_image, remaining)
            process.stdin.write(frame.tobytes())
        process.stdin.close()
        return_code = process.wait()
        error_output.seek(0)
        error_text = error_output.read().decode("utf-8", errors="replace")
        if return_code:
            raise RuntimeError(error_text[-1800:] or "FFmpeg no pudo completar la cuenta atrás.")
    except Exception:
        if process.poll() is None:
            process.kill()
            process.wait()
        raise
    finally:
        error_output.close()


def build_video(job_id, topic, count, voice, subtopics=None, random_seed=None, answer_history=None):
    try:
        update_job(job_id, status="processing", progress=4, message="Generando preguntas...")
        questions, source = generate_questions(
            topic,
            count,
            subtopics=subtopics,
            random_seed=random_seed,
            answer_history=answer_history,
        )
        update_job(job_id, source=source, progress=12, message="Preparando locución en español...")
        final_path = VIDEO_DIR / f"{job_id}.mp4"
        segments = []
        with tempfile.TemporaryDirectory(prefix=f"quiz_{job_id}_") as temporary_directory:
            work_dir = Path(temporary_directory)
            countdown_ticks = work_dir / "countdown_ticks.wav"
            answer_chime = work_dir / "answer_chime.wav"
            hook_text = HOOKS_BY_TOPIC[topic][0]
            hook_image = work_dir / "hook.png"
            hook_audio = work_dir / "hook.mp3"
            hook_segment = work_dir / "hook.mp4"
            render_hook_card(hook_text, topic).save(hook_image)
            asyncio.run(synthesize(hook_text, hook_audio, voice))
            encode_hook_scene(hook_text, topic, hook_segment, hook_audio)
            segments = [hook_segment]
            create_countdown_ticks(countdown_ticks)
            create_answer_chime(answer_chime)
            for index, question in enumerate(questions):
                fixed_five_question_video = count == 5
                question_text = question["question"] if fixed_five_question_video else f"Pregunta {index + 1}. {question['question']}"
                if not fixed_five_question_video:
                    question_text += " " + " ".join(
                        f"Opción {letter}: {question['options'][letter]}." for letter in LETTERS
                    )
                answer_text = f"Correcta: {question['answer']}, {question['options'][question['answer']]}!"
                question_audio = work_dir / f"question_{index:02d}.mp3"
                answer_audio = work_dir / f"answer_{index:02d}.mp3"
                asyncio.run(synthesize(question_text, question_audio, voice))
                asyncio.run(synthesize(answer_text, answer_audio, voice))
                question_audio_duration = audio_duration(question_audio)
                if not fixed_five_question_video:
                    question_duration = max(question_audio_duration + 0.15, 2.0)
                    question_image = work_dir / f"question_{index:02d}.png"
                    render_question_card(question, index, count).save(question_image)
                    question_segment = work_dir / f"question_{index:02d}.mp4"
                    encode_audio_scene(question_image, question_audio, question_segment, question_duration)
                    segments.append(question_segment)

                countdown_segment = work_dir / f"countdown_{index:02d}.mp4"
                question_tempo = 1.0
                encode_countdown_scene(
                    render_question_card(question, index, count),
                    countdown_segment,
                    tick_path=countdown_ticks,
                    audio_path=question_audio if fixed_five_question_video else None,
                    audio_tempo=question_tempo,
                )
                segments.append(countdown_segment)

                answer_image = work_dir / f"reveal_{index:02d}.png"
                render_question_card(question, index, count, answer_reveal=True).save(answer_image)
                answer_segment = work_dir / f"answer_{index:02d}.mp4"
                answer_tempo = 1.0
                encode_audio_scene(
                    answer_image,
                    answer_audio,
                    answer_segment,
                    3.5,
                    tempo=answer_tempo,
                    sound_effect_path=answer_chime,
                )
                segments.append(answer_segment)
                progress = 12 + int(78 * (index + 1) / count)
                update_job(job_id, progress=progress, message=f"Renderizando pregunta {index + 1} de {count}...")

            update_job(job_id, progress=94, message="Uniendo escenas y finalizando el MP4...")
            concat_file = work_dir / "segments.txt"
            concat_file.write_text(
                "".join(f"file '{segment.as_posix()}'\n" for segment in segments), encoding="utf-8"
            )
            final_command = [
                imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-f", "concat", "-safe", "0", "-i", str(concat_file),
                "-map", "0:v:0", "-map", "0:a:0", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "23",
                "-pix_fmt", "yuv420p", "-r", "30", "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2",
                "-af", "aresample=async=1:first_pts=0", "-movflags", "+faststart",
            ]
            if count == 5:
                final_command.extend(["-t", "42.5"])
            final_command.append(str(final_path))
            run_ffmpeg(final_command)
        correct_answers = [
            str(question["options"][question["answer"]]).strip()
            for question in questions
        ]
        update_job(
            job_id,
            status="complete",
            progress=100,
            message="Vídeo listo",
            video_url=f"/videos/{job_id}.mp4",
            correct_answers=correct_answers,
        )
    except Exception as error:
        update_job(job_id, status="error", message=f"No se pudo generar el vídeo: {error}")


@app.get("/")
def index():
    return render_template("index.html")


@app.post("/api/generate")
def start_generation():
    data = request.get_json(silent=True) or {}
    try:
        count = int(data.get("count", 5))
    except (TypeError, ValueError):
        return jsonify(error="El número de preguntas no es válido."), 400
    topic = str(data.get("topic", "Mezcla general"))
    voice = str(data.get("voice", "es-ES-ElviraNeural"))
    random_seed = str(data.get("random_seed", uuid.uuid4().hex[:12])).strip()[:80]
    answer_history = data.get("answer_history", [])
    if not isinstance(answer_history, list):
        answer_history = []
    answer_history = [str(answer).strip()[:80] for answer in answer_history if str(answer).strip()][-40:]
    if count not in (3, 5, 10):
        return jsonify(error="Elige 3, 5 o 10 preguntas."), 400
    if topic not in TOPICS:
        return jsonify(error="El tema seleccionado no es válido."), 400
    if voice not in ("es-ES-ElviraNeural", "es-ES-AlvaroNeural"):
        return jsonify(error="La voz seleccionada no es válida."), 400
    job_id = uuid.uuid4().hex
    with JOBS_LOCK:
        JOBS[job_id] = {"status": "queued", "progress": 0, "message": "En cola...", "video_url": None}
    subtopics = random.sample(list(TOPIC_SUBTOPICS.get(topic, SUBTOPICS)), 3)
    thread = threading.Thread(
        target=build_video,
        args=(job_id, topic, count, voice, subtopics, random_seed, answer_history),
        daemon=True,
    )
    thread.start()
    return jsonify(job_id=job_id), 202


@app.get("/api/status/<job_id>")
def generation_status(job_id):
    with JOBS_LOCK:
        job = JOBS.get(job_id)
        if job is None:
            return jsonify(error="No se encontró esta generación."), 404
        return jsonify(job.copy())


@app.get("/videos/<path:filename>")
def download_video(filename):
    return send_from_directory(VIDEO_DIR, filename, as_attachment=False, mimetype="video/mp4")


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="0.0.0.0", port=port, threaded=True)