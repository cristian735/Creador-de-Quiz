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
import uuid
import wave
from io import BytesIO
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlparse
from urllib.request import Request, urlopen

import edge_tts
import showcase
import imageio_ffmpeg
from flask import Flask, jsonify, render_template, request, send_from_directory
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

from quiz_content import LOCAL_URLS, add_relevant_images, build_visual_quiz, illustrated_questions


BASE_DIR = Path(__file__).resolve().parent
VIDEO_DIR = BASE_DIR / "static" / "videos"
QUESTIONS_FILE = BASE_DIR / "data" / "questions.json"
QUESTION_HISTORY_FILE = BASE_DIR / "data" / "question_history.json"
BACKGROUND_IMAGE_FILE = BASE_DIR / "static" / "quiz_background.png"
VIDEO_DIR.mkdir(parents=True, exist_ok=True)

app = Flask(__name__)
from search_visibility import configure_search
configure_search(app)
JOBS = {}
JOBS_LOCK = threading.Lock()
QUESTION_HISTORY_LOCK = threading.Lock()
MATH_TOPIC = "Matemáticas"
SUBSCRIBE_CUE = "Si te gusta este contenido, dale like y suscríbete."
TOPICS = ("Mezcla general", "Historia", "Geografía", "Biología", "Lengua", MATH_TOPIC)
QUESTION_IMAGE_PAGES = {
    "¿Qué estrecho separa Europa de África?": "Estrecho de Gibraltar",
    "¿Qué cordillera atraviesa gran parte de América del Sur?": "Cordillera de los Andes",
    "¿Qué imperio construyó la ciudad de Machu Picchu?": "Machu Picchu",
    "¿Qué civilización construyó las pirámides de Guiza?": "Pirámides de Egipto",
    "¿Qué planeta es conocido como el planeta rojo?": "Marte (planeta)",
    "¿Cuál es la capital de Australia?": "Canberra",
    "¿Qué orgánulo celular realiza principalmente la fotosíntesis?": "Fotosíntesis",
    "¿Qué ciudad romana quedó sepultada por el Vesubio?": "Pompeya",
    "¿Qué pueblo construyó la ciudad de Petra?": "Petra",
    "¿Qué hallazgo ayudó a descifrar los jeroglíficos egipcios?": "Piedra de Rosetta",
    "¿Qué imperio tuvo Constantinopla como capital durante siglos?": "Imperio bizantino",
    "¿En qué país comenzó la Revolución Industrial?": "Reino Unido",
    "¿Cómo se llamaba la capital del Imperio azteca?": "Tenochtitlan",
    "¿Qué reina inglesa reinaba durante la derrota de la Armada Invencible?": "Isabel I de Inglaterra",
    "¿Quién fue la primera mujer en recibir un Nobel?": "Marie Curie",
    "¿Qué país rodea completamente a Lesoto?": "Sudáfrica",
    "¿Qué río atraviesa Bagdad?": "Tigris",
    "¿Qué estrecho conecta el mar Negro con el mar de Mármara?": "Estrecho del Bósforo",
    "¿Cuál es la isla más grande del mundo?": "Groenlandia",
    "¿Qué mar no tiene costas terrestres?": "Mar de los Sargazos",
    "¿En qué país se encuentra gran parte del desierto de Atacama?": "Chile",
    "¿En qué país africano se eleva el Kilimanjaro?": "Tanzania",
    "¿En qué mar desemboca el Danubio?": "Mar Negro",
    "¿En qué país está el salar de Uyuni?": "Salar de Uyuni",
    "¿En qué océano está la fosa de las Marianas?": "Fosa de las Marianas",
    "¿Qué anfibio puede regenerar extremidades durante toda su vida?": "Ambystoma mexicanum",
    "¿Qué insecto realiza una migración multigeneracional desde Norteamérica?": "Danaus plexippus",
}
DIFFICULTY_LEVELS = {
    "facil": "Fácil · 3º de ESO",
    "medio": "Medio · 4º de ESO",
    "dificil": "Difícil · 1º de Bachillerato",
}

def make_hook_text(topic, count, difficulty, style="clasico"):
    level_name = DIFFICULTY_LEVELS[difficulty].split(" · ")[0].lower()
    subject = "cultura general" if topic == "Mezcla general" else topic
    if style in VISUAL_STYLES and style != "banderas":
        return f"{count} preguntas sobre {subject}"
    return f"{count} preguntas nivel {level_name} sobre {subject}"
TOPIC_SUBTOPICS = {
    "Historia": (
        "monumentos históricos", "personajes olvidados", "inventos históricos", "civilizaciones antiguas", "guerras clave", "exploradores", "archivos y descubrimientos", "costumbres antiguas",
        "arqueología sorprendente", "reinos medievales", "rutas comerciales", "revoluciones", "vida cotidiana antigua", "mujeres de la historia", "imperios menos conocidos", "códigos y leyes antiguas",
        "misterios sin resolver", "medicina histórica", "comunicaciones del pasado", "artefactos arqueológicos", "historia de la alimentación", "migraciones históricas", "inventos militares", "ciudades desaparecidas",
        "biografías inesperadas", "tratados y diplomacia", "navegación antigua", "origen de tradiciones", "historia de la ciencia", "culturas precolombinas",
    ),
    "Geografía": (
        "países poco conocidos", "ríos y lagos", "climas extremos", "islas singulares", "mapas y fronteras", "cordilleras", "ciudades portuarias", "desiertos y polos",
        "capitales curiosas", "estrechos y canales", "volcanes activos", "mares y corrientes", "fronteras insólitas", "puntos más remotos", "archipiélagos", "paisajes kársticos",
        "países sin litoral", "enclaves y exclaves", "lagos de altura", "cascadas famosas", "selvas y biomas", "placas tectónicas", "rutas migratorias", "densidad de población",
        "topónimos curiosos", "microestados", "recursos naturales", "líneas de latitud", "fronteras fluviales", "geografía urbana",
    ),
    "Biología": (
        "animales marinos", "cuerpo humano", "ecosistemas", "microscopía", "plantas extraordinarias", "animales nocturnos", "biodiversidad", "genética básica",
        "simbiosis", "adaptaciones extremas", "órganos sorprendentes", "células especializadas", "polinización", "cadenas alimentarias", "hongos", "bioluminiscencia",
        "migraciones animales", "microorganismos útiles", "venenos naturales", "regeneración animal", "parásitos", "fósiles vivientes", "camuflaje", "sueño animal",
        "sistema inmunitario", "ADN y herencia", "plantas carnívoras", "arrecifes de coral", "comunicación animal", "extinciones y conservación",
    ),
    "Lengua": (
        "palabras poco comunes", "literatura española", "signos de puntuación", "lenguas de España", "etimologías", "figuras literarias", "dialectos", "normas ortográficas",
        "falsos amigos", "palíndromos", "refranes", "préstamos lingüísticos", "palabras intraducibles", "origen de apellidos", "acentuación", "homófonos",
        "narradores literarios", "géneros y subgéneros", "recursos poéticos", "familias de palabras", "lenguas romances", "expresiones regionales", "prefijos y sufijos", "arcaísmos",
        "cambios semánticos", "onomatopeyas", "conectores del discurso", "abreviaturas y siglas", "teatro clásico", "origen de expresiones",
    ),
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

    if preferred_source == "offline":
        source = "offline"
    elif preferred_count == count:
        source = preferred_source
    elif preferred_count:
        source = "mixed"
    else:
        source = "offline"
    validated = validate_questions(selected, count, topic=topic)
    return shuffle_answer_positions(validated), source


def validate_questions(questions, requested_count, topic=None, difficulty="medio"):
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
        cleaned_question = {
            "topic": str(question.get("topic", topic or "Mezcla general")),
            "question": text,
            "options": normalized_options,
            "answer": answer,
            "difficulty": difficulty,
        }
        if question.get("subtopic"):
            cleaned_question["subtopic"] = str(question["subtopic"]).strip()
        cleaned.append(cleaned_question)
    return cleaned


def shuffle_answer_positions(questions):
    shuffled_questions = []
    for question in questions:
        original_answer = question["answer"]
        options = list(question["options"].items())
        random.shuffle(options)
        shuffled_options = {}
        shuffled_answer = ""
        for letter, (original_letter, option_text) in zip(LETTERS, options):
            shuffled_options[letter] = option_text
            if original_letter == original_answer:
                shuffled_answer = letter
        shuffled_questions.append({
            **question,
            "options": shuffled_options,
            "answer": shuffled_answer,
        })
    return shuffled_questions


HARD_SUBTOPICS = {
    "ADN y herencia", "células especializadas", "sistema inmunitario", "ecosistemas",
    "placas tectónicas", "narradores literarios", "lenguas romances", "figuras literarias",
    "reinos medievales", "imperios menos conocidos", "tratados y diplomacia", "culturas precolombinas",
}
EASY_SUBTOPICS = {
    "cuerpos humanos", "cuerpo humano", "órganos sorprendentes", "plantas extraordinarias",
    "capitales curiosas", "capitales", "países poco conocidos", "ríos y lagos", "desiertos y polos",
    "islas singulares", "estrechos y canales", "ciudades portuarias", "inventos históricos",
    "exploradores", "civilizaciones antiguas", "gramática y sintaxis", "acentuación",
    "signos de puntuación", "palabras poco comunes", "geografía urbana",
}
MEDIUM_SUBTOPICS = {
    "órganos sorprendentes", "plantas extraordinarias", "cuerpos humanos", "cordilleras",
    "ríos y lagos", "estrechos y canales", "ciudades portuarias", "generos y subgéneros",
    "recursos naturales", "revoluciones", "civilizaciones antiguas", "arqueología sorprendente",
}


def question_difficulty(question):
    explicit = str(question.get("difficulty", "")).strip().casefold()
    if explicit in DIFFICULTY_LEVELS:
        return explicit
    subtopic = str(question.get("subtopic", ""))
    if subtopic in HARD_SUBTOPICS:
        return "dificil"
    if subtopic in EASY_SUBTOPICS:
        return "facil"
    if subtopic in MEDIUM_SUBTOPICS:
        return "medio"

    advanced_markers = (
        "omnisciente", "omnipotente", "oxímoron", "metonimia", "dubitativa",
        "criptobiosis", "hemoglobina", "linfocitos", "hemisferios",
        "fosa de las marianas", "bizantino", "cuneiforme", "babilonio",
    )
    basic_markers = ("cuál es", "cuántos lados", "símbolo químico", "órgano más grande")
    text = question.get("question", "").casefold()
    if any(marker in text for marker in advanced_markers):
        return "dificil"
    if any(marker in text for marker in basic_markers):
        return "facil"
    return "medio"


def fallback_questions(topic, count, subtopics=None, difficulty="medio"):
    pool = load_fallback_questions()
    topic_pool = pool if topic == "Mezcla general" else [question for question in pool if question["topic"] == topic]
    selected_subtopics = set(subtopics or ())
    matching = [question for question in topic_pool if question.get("subtopic") in selected_subtopics]
    remaining = [question for question in topic_pool if question not in matching]
    random.shuffle(matching)
    random.shuffle(remaining)
    level_pool = [question for question in matching + remaining if question_difficulty(question) == difficulty]
    fallback_pool = matching + remaining
    questions, _ = choose_fresh_questions(level_pool or fallback_pool, topic, count, "offline")
    for question in questions:
        question["difficulty"] = difficulty
    return questions


def format_math_number(value):
    return f"{value:,}".replace(",", ".")


def _math_easy_operation():
    kind = random.choice(("suma", "resta", "multiplicacion", "division"))
    if kind == "suma":
        a, b = random.randint(11, 89), random.randint(11, 89)
        return f"¿Cuánto es {a} + {b}?", a + b
    if kind == "resta":
        a = random.randint(41, 99)
        b = random.randint(11, a - 10)
        return f"¿Cuánto es {a} − {b}?", a - b
    if kind == "multiplicacion":
        a, b = random.randint(2, 10), random.randint(2, 12)
        return f"¿Cuánto es {a} × {b}?", a * b
    divisor, quotient = random.randint(2, 9), random.randint(2, 12)
    return f"¿Cuánto es {divisor * quotient} ÷ {divisor}?", quotient


def _math_medium_operation():
    kind = random.choice(("suma_resta", "porcentaje", "producto", "cuadrado", "ecuacion"))
    if kind == "suma_resta":
        a, b = random.randint(101, 499), random.randint(21, 89)
        if random.random() < 0.5:
            return f"¿Cuánto es {a} + {b}?", a + b
        return f"¿Cuánto es {a} − {b}?", a - b
    if kind == "porcentaje":
        percent = random.choice((10, 20, 25, 50, 75))
        base = random.randrange(40, 401, 20)
        return f"¿Cuánto es el {percent} % de {base}?", base * percent // 100
    if kind == "producto":
        factor, other = random.choice((11, 12, 15, 25)), random.randint(4, 12)
        return f"¿Cuánto es {factor} × {other}?", factor * other
    if kind == "cuadrado":
        n = random.randint(11, 25)
        return f"¿Cuánto es {n}²?", n * n
    unknown, factor = random.randint(5, 30), random.randint(2, 9)
    return f"¿Cuál es el valor de x si {factor}x = {factor * unknown}?", unknown


def _math_hard_operation():
    kind = random.choice(("potencia", "raiz", "diferencia_cuadrados", "cuadrado_cercano", "precio"))
    if kind == "potencia":
        exponent = random.randint(5, 10)
        return f"¿Cuánto es 2^{exponent}?", 2 ** exponent
    if kind == "raiz":
        root = random.randint(11, 30)
        return f"¿Cuánto es √{root * root}?", root
    if kind == "diferencia_cuadrados":
        k = random.randint(1, 15)
        return f"¿Cuánto es {100 - k} × {100 + k}?", 10000 - k * k
    if kind == "cuadrado_cercano":
        k = random.randint(1, 5)
        return f"¿Cuánto es {100 - k}²?", (100 - k) ** 2
    base = random.randrange(100, 501, 25)
    return f"Un precio de {base} € sube un 20 % y luego baja un 20 %. ¿Cuánto cuesta ahora?", base * 24 // 25


MATH_OPERATIONS_BY_DIFFICULTY = {
    "facil": _math_easy_operation,
    "medio": _math_medium_operation,
    "dificil": _math_hard_operation,
}


def _math_distractors(answer):
    spread = max(2, abs(answer) // 8)
    candidates = [answer + offset for offset in range(-3 * spread, 3 * spread + 1) if offset and answer + offset > 0]
    return random.sample(candidates, 3)


def generate_math_questions(count, difficulty="medio"):
    build_operation = MATH_OPERATIONS_BY_DIFFICULTY[difficulty]
    questions, seen_texts = [], set()
    for _ in range(count * 50):
        if len(questions) == count:
            break
        text, answer = build_operation()
        if text in seen_texts:
            continue
        seen_texts.add(text)
        values = [answer, *_math_distractors(answer)]
        random.shuffle(values)
        questions.append({
            "topic": MATH_TOPIC,
            "question": text,
            "options": {letter: format_math_number(value) for letter, value in zip(LETTERS, values)},
            "answer": LETTERS[values.index(answer)],
            "difficulty": difficulty,
        })
    if len(questions) < count:
        raise ValueError("No se pudieron generar suficientes operaciones.")
    return questions


def generate_questions(topic, count, subtopics=None, random_seed=None, answer_history=None, difficulty="medio"):
    subtopics = subtopics or random.sample(list(TOPIC_SUBTOPICS.get(topic, SUBTOPICS)), 3)
    if difficulty not in DIFFICULTY_LEVELS:
        difficulty = "medio"
    if topic == MATH_TOPIC:
        return generate_math_questions(count, difficulty), "calculo"
    return fallback_questions(topic, count, subtopics, difficulty), "offline"


def update_job(job_id, **changes):
    with JOBS_LOCK:
        if job_id in JOBS:
            JOBS[job_id].update(changes)


def get_font(size):
    for font_path in FONT_PATHS:
        if font_path.exists():
            return ImageFont.truetype(str(font_path), size=size)
    return ImageFont.load_default()


def wikimedia_json(endpoint, parameters):
    url = endpoint + "?" + urlencode(parameters)
    request_object = Request(url, headers={"User-Agent": "QuizLab/1.0 (educational quiz video)"})
    with urlopen(request_object, timeout=5) as response:
        return json.load(response)


def _visual_answer_title(question_text, answer_text):
    if not answer_text:
        return None

    visual_questions = (
        "capital", "¿qué país", "¿en qué país", "¿qué río", "¿qué lago",
        "¿qué estrecho", "¿qué cordillera", "¿qué montaña", "¿qué isla",
        "¿qué mar", "¿qué desierto", "¿qué océano", "¿qué volcán",
        "¿qué planeta", "¿qué ciudad", "¿qué pueblo", "¿qué imperio",
        "¿qué civilización", "¿qué hallazgo", "¿qué anfibio",
        "¿qué insecto", "¿qué animal", "¿qué estructura",
    )
    normalized = question_text.casefold()
    if not any(marker in normalized for marker in visual_questions):
        return None

    title = answer_text.strip()
    for prefix in ("La ", "El ", "Los ", "Las ", "Un ", "Una "):
        if title.startswith(prefix):
            title = title[len(prefix):]
            break
    if title in {"A", "B", "C", "D", "Sí", "No"}:
        return None
    return title


@lru_cache(maxsize=64)
def find_question_image(question_text, answer_text=None):
    page_title = QUESTION_IMAGE_PAGES.get(question_text)
    if not page_title:
        page_title = _visual_answer_title(question_text, answer_text)
    if not page_title:
        return None
    try:
        wikipedia = wikimedia_json("https://es.wikipedia.org/w/api.php", {
            "action": "query", "format": "json", "prop": "pageimages",
            "piprop": "name", "redirects": "1", "titles": page_title,
        })
        page = next(iter(wikipedia["query"]["pages"].values()))
        filename = page.get("pageimage")
        if not filename:
            return None
        commons = wikimedia_json("https://commons.wikimedia.org/w/api.php", {
            "action": "query", "format": "json", "prop": "imageinfo",
            "iiprop": "url|mime|extmetadata", "iiurlwidth": "1000", "titles": "File:" + filename,
        })
        file_page = next(iter(commons["query"]["pages"].values()))
        info = file_page["imageinfo"][0]
        license_name = info.get("extmetadata", {}).get("LicenseShortName", {}).get("value", "")
        if license_name.casefold() not in {"public domain", "cc0", "cc0 1.0"}:
            return None
        if info.get("mime") not in {"image/jpeg", "image/png", "image/webp"}:
            return None
        image_url = info.get("thumburl")
        if not image_url or urlparse(image_url).hostname not in {"upload.wikimedia.org", "thumb.wikimedia.org"}:
            return None
        image_request = Request(image_url, headers={"User-Agent": "QuizLab/1.0 (educational quiz video)"})
        with urlopen(image_request, timeout=5) as response:
            image_data = response.read(5_000_001)
        if len(image_data) > 5_000_000:
            return None
        with Image.open(BytesIO(image_data)) as image:
            image.load()
            return image.convert("RGB")
    except (HTTPError, URLError, TimeoutError, OSError, ValueError, KeyError, IndexError, StopIteration, AttributeError, TypeError):
        return None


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


def fit_video_text(draw, text, max_width, max_height, initial_size, minimum_size=18, line_gap=10):
    for size in range(initial_size, minimum_size - 1, -2):
        font = get_font(size)
        lines = wrap_text(draw, text, font, max_width)
        widths = [draw.textbbox((0, 0), line, font=font)[2] for line in lines]
        line_height = font.getbbox("Ag")[3] - font.getbbox("Ag")[1]
        if max(widths, default=0) <= max_width and len(lines) * line_height + (len(lines) - 1) * line_gap <= max_height:
            return font, lines, line_height
    font = get_font(minimum_size)
    line_height = font.getbbox("Ag")[3] - font.getbbox("Ag")[1]
    max_lines = max(1, (max_height + line_gap) // (line_height + line_gap))
    lines = wrap_text(draw, text, font, max_width)[:max_lines]
    if len(" ".join(lines)) < len(text.strip()):
        lines[-1] += "…"
    while draw.textbbox((0, 0), lines[-1], font=font)[2] > max_width:
        lines[-1] = lines[-1][:-2].rstrip() + "…"
    return font, lines, line_height


def draw_centered_lines(draw, lines, font, center_x, top, fill, line_gap=12):
    y = top
    for line in lines:
        bounds = draw.textbbox((0, 0), line, font=font)
        line_height = bounds[3] - bounds[1]
        draw.text((center_x - (bounds[2] - bounds[0]) / 2, y), line, font=font, fill=fill)
        y += line_height + line_gap
    return y


def render_hook_card(hook_text, topic="Mezcla general", animation_progress=1.0, difficulty="medio"):
    return showcase.intro("QuizLab", hook_text, "¿Cuántas acertarás?", progress=animation_progress)


def render_question_card(question, index, total, countdown=None, answer_reveal=False,
                         question_image=None, subscribe_prompt=False, option_images=None):
    level = DIFFICULTY_LEVELS[question_difficulty(question)].split()[0]
    image = showcase.card(question.get("topic","QuizLab"), question["question"],
                          question["options"], question["answer"], index, total,
                          answer_reveal, question_image, option_images,
                          "¡Acierto!  ·  Dale like y suscríbete" if subscribe_prompt else "",
                          level=level, seconds=None)
    if countdown is not None and not answer_reveal:
        overlay = render_countdown_overlay(countdown)
        image.paste(overlay,(100,1450),overlay)
    return image


def render_countdown_overlay(countdown):
    return showcase.clock(countdown)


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


async def synthesize_question_pair(question_text, question_path, answer_text, answer_path, voice):
    await asyncio.gather(
        synthesize(question_text, question_path, voice),
        synthesize(answer_text, answer_path, voice),
    )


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


def encode_hook_scene(hook_text, topic, output_path, audio_path, difficulty="medio"):
    keyframe_rate = 30
    keyframe_count = 106
    with tempfile.TemporaryDirectory(prefix="quiz_hook_frames_") as temporary_directory:
        frames_dir = Path(temporary_directory)
        for frame_index in range(keyframe_count):
            progress = frame_index / (keyframe_count - 1)
            frame_path = frames_dir / f"hook_{frame_index:02d}.png"
            render_hook_card(hook_text, topic, progress, difficulty).save(frame_path)

        run_ffmpeg([
            imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-framerate", str(keyframe_rate),
            "-i", str(frames_dir / "hook_%02d.png"), "-i", str(audio_path),
            "-t", "3.5", "-vf", "fps=30,format=yuv420p", "-r", "30",
            "-c:v", "libx264", "-preset", "ultrafast", "-crf", "23", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-ac", "2",
            "-af", "apad,atrim=duration=3.5", str(output_path),
        ])


def encode_audio_scene(image_path, audio_path, output_path, duration, tempo=1.0, sound_effect_path=None):
    command = [
        imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loop", "1", "-framerate", "30", "-i", str(image_path),
        "-i", str(audio_path),
    ]
    if sound_effect_path is not None:
        command.extend(["-i", str(sound_effect_path)])
    command.extend([
        "-t", f"{duration:.3f}", "-vf", "format=yuv420p", "-r", "30",
        "-c:v", "libx264", "-preset", "ultrafast", "-crf", "23", "-c:a", "aac", "-b:a", "128k",
        "-ar", "44100", "-ac", "2",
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
    temporary_background_path = None
    if isinstance(question_image, Image.Image):
        background_file = tempfile.NamedTemporaryFile(prefix="quiz_countdown_", suffix=".png", delete=False)
        temporary_background_path = Path(background_file.name)
        background_file.close()
        question_image.save(temporary_background_path)
        background_path = temporary_background_path
    else:
        background_path = Path(question_image)

    command = [
        imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loop", "1", "-framerate", str(frame_rate),
        "-i", str(background_path), "-f", "rawvideo", "-pixel_format", "rgba",
        "-video_size", "800x400", "-framerate", str(frame_rate), "-i", "-",
    ]
    if audio_path is None:
        command.extend(["-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo"])
    else:
        command.extend(["-i", str(audio_path)])
    command.extend(["-i", str(tick_path)])
    voice_filter = f"{atempo_filter(audio_tempo)},apad,atrim=duration=5,asetpts=N/SR/TB"
    filter_graph = (
        "[0:v][1:v]overlay=100:1450:shortest=1,format=yuv420p[v];"
        f"[2:a]{voice_filter}[voice];[3:a]volume=0.42[ticks];"
        "[voice][ticks]amix=inputs=2:duration=first:dropout_transition=0,"
        "alimiter=limit=0.95[aout]"
    )
    command.extend([
        "-filter_complex", filter_graph,
        "-map", "[v]", "-map", "[aout]", "-frames:v", str(frame_count), "-t", "5",
        "-r", "30", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "23",
        "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-ac", "2",
    ])
    command.extend(["-shortest", str(output_path)])
    error_output = tempfile.TemporaryFile()
    process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=error_output)
    try:
        for frame_index in range(frame_count):
            remaining = 5.0 * (frame_count - 1 - frame_index) / (frame_count - 1)
            frame = render_countdown_overlay(remaining)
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
        if temporary_background_path is not None:
            temporary_background_path.unlink(missing_ok=True)


QUIZ_STYLES = ("clasico", "general", "imagenes", "fotos", "lugares", "animales", "banderas", "verdadero")
VISUAL_STYLES = ("fotos", "lugares", "animales", "banderas")
STYLE_TOPICS = {"general": "Mezcla general", "lugares": "Geografía", "banderas": "Geografía", "animales": "Biología", "fotos": "Biología"}


def questions_for_style(style, topic, count, difficulty="medio", subtopics=None, random_seed=None, answer_history=None):
    topic = STYLE_TOPICS.get(style, topic)
    if style == "imagenes":
        return illustrated_questions(topic, count, difficulty), "catalogo"
    if style in VISUAL_STYLES:
        return build_visual_quiz(style, count, difficulty), "catalogo"
    questions, source = generate_questions(
        topic, count, subtopics=subtopics, random_seed=random_seed,
        answer_history=answer_history, difficulty=difficulty,
    )
    if style == "verdadero":
        converted = []
        for question in questions:
            correct = question["options"][question["answer"]]
            present_correct = random.choice((True, False))
            proposed = correct if present_correct else random.choice([
                value for letter, value in question["options"].items()
                if letter != question["answer"] and value != correct
            ])
            converted.append({
                **question,
                "question": f"¿La respuesta a «{question['question']}» es «{proposed}»?",
                "options": {"A": "Verdadero", "B": "Falso"},
                "answer": "A" if present_correct else "B",
                "explanation": f"La respuesta correcta es: {correct}.",
                "type": "verdadero",
            })
        questions = converted
    return questions, source


@lru_cache(maxsize=16)
def load_video_image(url):
    try:
        if url in LOCAL_URLS:
            with Image.open(BASE_DIR / url.lstrip("/")) as image:
                if "transparency" in image.info or "A" in image.getbands():
                    rgba = image.convert("RGBA")
                    background = Image.new("RGB", image.size, (19, 10, 37))
                    background.paste(rgba, mask=rgba.getchannel("A"))
                    return background
                return image.convert("RGB")
        if urlparse(url).scheme != "https" or urlparse(url).hostname not in {"upload.wikimedia.org", "thumb.wikimedia.org"}:
            return None
        image_request = Request(url, headers={"User-Agent": "QuizLab/1.0 (educational quiz video)"})
        with urlopen(image_request, timeout=5) as response:
            image_data = response.read(5_000_001)
        if len(image_data) > 5_000_000:
            return None
        with Image.open(BytesIO(image_data)) as image:
            image.load()
            return image.convert("RGB")
    except (HTTPError, URLError, TimeoutError, OSError, ValueError):
        return None


def video_image_from_metadata(metadata):
    if not metadata or not metadata.get("license", "").casefold().startswith(("public domain", "cc0")):
        return None
    return load_video_image(metadata.get("url", ""))


def prepare_video_visuals(question, style):
    question = dict(question)
    question_image = None
    option_images = None
    if style in VISUAL_STYLES:
        if style in ("fotos", "banderas") and question.get("option_images"):
            option_images = {
                letter: video_image_from_metadata(question["option_images"][letter])
                for letter in question["options"]
            }
            if not all(option_images.values()):
                option_images = None
                if style == "banderas":
                    question["question"] = f"¿A qué país pertenece la bandera descrita? {question.get('fallback', '')}".strip()
        elif style != "fotos":
            question_image = video_image_from_metadata(question.get("image"))
        if not question_image and not option_images:
            prompt = {
                "fotos": "¿Qué animal describe esta pista?",
                "animales": "¿Qué animal describe esta pista?",
                "lugares": "¿Qué lugar describe esta pista?",
                "banderas": "¿A qué país pertenece la bandera descrita?",
            }[style]
            question["question"] = f"{prompt} {question['fallback']}"
    elif style == "imagenes":
        question_image = video_image_from_metadata(question.get("image"))
    return question, question_image, option_images


def build_video(job_id, topic, count, voice, subtopics=None, random_seed=None, answer_history=None, difficulty="medio", style="clasico"):
    try:
        update_job(job_id, status="processing", progress=4, message="Generando preguntas...")
        topic = STYLE_TOPICS.get(style, topic)
        questions, source = questions_for_style(style, topic, count, difficulty, subtopics, random_seed, answer_history)
        update_job(job_id, source=source, progress=12, message="Preparando locución en español...")
        final_path = VIDEO_DIR / f"{job_id}.mp4"
        segments = []
        with tempfile.TemporaryDirectory(prefix=f"quiz_{job_id}_") as temporary_directory:
            work_dir = Path(temporary_directory)
            countdown_ticks = work_dir / "countdown_ticks.wav"
            answer_chime = work_dir / "answer_chime.wav"
            hook_text = make_hook_text(topic, count, difficulty, style)
            hook_difficulty = None if style in VISUAL_STYLES and style != "banderas" else difficulty
            hook_image = work_dir / "hook.png"
            hook_audio = work_dir / "hook.mp3"
            hook_segment = work_dir / "hook.mp4"
            render_hook_card(hook_text, topic, 1.0, hook_difficulty).save(hook_image)
            asyncio.run(synthesize(hook_text, hook_audio, voice))
            encode_hook_scene(hook_text, topic, hook_segment, hook_audio, hook_difficulty)
            segments = [hook_segment]
            create_countdown_ticks(countdown_ticks)
            create_answer_chime(answer_chime)
            for index, question in enumerate(questions):
                answer_text = question["options"].get(question["answer"])
                question, question_image, option_images = prepare_video_visuals(question, style)
                if style in ("clasico", "general", "verdadero") and topic != MATH_TOPIC:
                    question_image = find_question_image(question["question"], answer_text)
                fixed_five_question_video = count == 5
                question_text = question["question"] if fixed_five_question_video else f"Pregunta {index + 1}. {question['question']}"
                if not fixed_five_question_video:
                    question_text += " " + " ".join(
                        f"Opción {letter}: {text}." for letter, text in question["options"].items()
                        if not option_images
                    )
                answer_text = f"Correcta: {question['answer']}, {question['options'][question['answer']]}!"
                show_subscribe = index == 1 and count >= 3
                if show_subscribe:
                    answer_text = f"{answer_text} {SUBSCRIBE_CUE}"
                question_audio = work_dir / f"question_{index:02d}.mp3"
                answer_audio = work_dir / f"answer_{index:02d}.mp3"
                asyncio.run(
                    synthesize_question_pair(question_text, question_audio, answer_text, answer_audio, voice)
                )
                question_audio_duration = audio_duration(question_audio)
                use_countdown_voice = fixed_five_question_video and (style == "clasico" or question_audio_duration <= 5)
                if not use_countdown_voice:
                    question_duration = max(question_audio_duration + 0.15, 2.0)
                    question_frame_path = work_dir / f"question_{index:02d}.png"
                    render_question_card(question, index, count, question_image=question_image, option_images=option_images).save(question_frame_path)
                    question_segment = work_dir / f"question_{index:02d}.mp4"
                    encode_audio_scene(question_frame_path, question_audio, question_segment, question_duration)
                    segments.append(question_segment)

                countdown_segment = work_dir / f"countdown_{index:02d}.mp4"
                question_tempo = 1.0
                encode_countdown_scene(
                    render_question_card(question, index, count, question_image=question_image, option_images=option_images),
                    countdown_segment,
                    tick_path=countdown_ticks,
                    audio_path=question_audio if use_countdown_voice else None,
                    audio_tempo=question_tempo,
                )
                segments.append(countdown_segment)

                answer_image = work_dir / f"reveal_{index:02d}.png"
                render_question_card(
                    question, index, count, answer_reveal=True, question_image=question_image, subscribe_prompt=show_subscribe, option_images=option_images
                ).save(answer_image)
                answer_segment = work_dir / f"answer_{index:02d}.mp4"
                answer_tempo = 1.0
                answer_duration = 3.5
                if show_subscribe:
                    answer_duration = max(7.0, audio_duration(answer_audio) + 0.25)
                encode_audio_scene(
                    answer_image,
                    answer_audio,
                    answer_segment,
                    answer_duration,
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
                "-map", "0:v:0", "-map", "0:a:0", "-c", "copy", "-movflags", "+faststart",
            ]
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
    return render_template("index.html", long_topics=TOPICS)


@app.get("/api/design-preview.png")
def design_preview():
    sample = render_question_card(load_fallback_questions()[0], 0, 5, countdown=3)
    data = BytesIO()
    sample.resize((540, 960), Image.Resampling.LANCZOS).save(data, "PNG")
    return data.getvalue(), 200, {"Content-Type": "image/png", "Cache-Control": "no-store"}


@app.post("/api/quiz")
def create_interactive_quiz():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error="La solicitud del quiz no es válida."), 400
    topic = data.get("topic", "Mezcla general")
    count = data.get("count", 5)
    style = data.get("style", "clasico")
    difficulty = str(data.get("difficulty", "medio")).strip().casefold()
    if difficulty not in DIFFICULTY_LEVELS:
        difficulty = "medio"
    if not isinstance(topic, str) or topic not in TOPICS or type(count) is not int or count not in (3, 5, 10) or style not in QUIZ_STYLES:
        return jsonify(error="Selecciona un tema y una cantidad válidos."), 400
    try:
        questions, source = questions_for_style(style, topic, count, difficulty)
        if style not in VISUAL_STYLES and style != "imagenes":
            questions = add_relevant_images(questions)
    except (ValueError, OSError) as error:
        app.logger.exception("No se pudo crear el quiz interactivo")
        return jsonify(error=str(error)), 500
    return jsonify(questions=questions, source=source, topic=topic, style=style)


@app.post("/api/generate")
def start_generation():
    data = request.get_json(silent=True) or {}
    try:
        count = int(data.get("count", 5))
    except (TypeError, ValueError):
        return jsonify(error="El número de preguntas no es válido."), 400
    topic = str(data.get("topic", "Mezcla general"))
    voice = str(data.get("voice", "es-ES-ElviraNeural"))
    style = data.get("style", "clasico")
    difficulty = str(data.get("difficulty", "medio")).strip().casefold()
    random_seed = str(data.get("random_seed", uuid.uuid4().hex[:12])).strip()[:80]
    answer_history = data.get("answer_history", [])
    if not isinstance(answer_history, list):
        answer_history = []
    answer_history = [str(answer).strip()[:80] for answer in answer_history if str(answer).strip()][-40:]
    if count not in (3, 5, 10):
        return jsonify(error="Elige 3, 5 o 10 preguntas."), 400
    if topic not in TOPICS:
        return jsonify(error="El tema seleccionado no es válido."), 400
    if style not in QUIZ_STYLES:
        return jsonify(error="El tipo de quiz seleccionado no es válido."), 400
    if difficulty not in DIFFICULTY_LEVELS:
        return jsonify(error="La dificultad seleccionada no es válida."), 400
    if voice not in ("es-ES-ElviraNeural", "es-ES-AlvaroNeural"):
        return jsonify(error="La voz seleccionada no es válida."), 400
    job_id = uuid.uuid4().hex
    with JOBS_LOCK:
        JOBS[job_id] = {"status": "queued", "progress": 0, "message": "En cola...", "video_url": None}
    effective_topic = STYLE_TOPICS.get(style, topic)
    subtopics = random.sample(list(TOPIC_SUBTOPICS.get(effective_topic, SUBTOPICS)), 3)
    thread = threading.Thread(
        target=build_video,
        args=(job_id, effective_topic, count, voice, subtopics, random_seed, answer_history, difficulty, style),
        daemon=True,
    )
    thread.start()
    return jsonify(job_id=job_id), 202


@app.post("/api/generate-long")
def start_long_generation():
    from long_video import LONG_QUESTION_COUNT, build_long_video

    data = request.get_json(silent=True) or {}
    topic = str(data.get("topic", "Geografía"))
    voice = str(data.get("voice", "es-ES-ElviraNeural"))
    difficulty = str(data.get("difficulty", "medio")).strip().casefold()
    if topic not in TOPICS:
        return jsonify(error="El tema seleccionado no es válido."), 400
    if difficulty not in DIFFICULTY_LEVELS:
        return jsonify(error="La dificultad seleccionada no es válida."), 400
    if voice not in ("es-ES-ElviraNeural", "es-ES-AlvaroNeural"):
        return jsonify(error="La voz seleccionada no es válida."), 400
    job_id = uuid.uuid4().hex
    with JOBS_LOCK:
        JOBS[job_id] = {"status": "queued", "progress": 0, "message": "En cola...", "video_url": None}
    thread = threading.Thread(target=build_long_video, args=(job_id, difficulty, voice, topic), daemon=True)
    thread.start()
    return jsonify(job_id=job_id, count=LONG_QUESTION_COUNT), 202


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


from studio import studio, LOCK as studio_lock
app.register_blueprint(studio)


@app.get("/api/runtime")
def runtime():
    with JOBS_LOCK:
        busy = any(job["status"] in ("queued", "processing") for job in JOBS.values())
    return jsonify(app="QuizLab", design="Pop", busy=busy or studio_lock.locked())


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="0.0.0.0", port=port, threaded=True)
