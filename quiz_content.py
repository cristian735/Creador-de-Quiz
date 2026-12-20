import html
import json
import random
from html.parser import HTMLParser
from urllib.parse import urlencode, urlparse
from urllib.request import Request, urlopen


PLACES = (
    ("Torre Eiffel", "Eiffel Tower", "Esta torre de hierro se encuentra en París."),
    ("Coliseo", "Colosseum", "Este anfiteatro romano se encuentra en Italia."),
    ("Machu Picchu", "Machu Picchu", "Esta ciudadela inca se encuentra en Perú."),
    ("Taj Mahal", "Taj Mahal", "Este mausoleo de mármol se encuentra en la India."),
    ("Gran Muralla China", "Great Wall of China", "Esta fortificación histórica atraviesa el norte de China."),
    ("Estatua de la Libertad", "Statue of Liberty", "Esta estatua se encuentra en el puerto de Nueva York."),
    ("Sagrada Familia", "Sagrada Família", "Esta basílica de Gaudí se encuentra en Barcelona."),
    ("Ópera de Sídney", "Sydney Opera House", "Este edificio de cubiertas blancas está en Australia."),
    ("Cristo Redentor", "Christ the Redeemer (statue)", "Esta estatua domina Río de Janeiro desde el Corcovado."),
    ("Stonehenge", "Stonehenge", "Este monumento prehistórico está formado por grandes piedras en Inglaterra."),
)

ANIMALS = (
    ("Guepardo", "Cheetah", "Es un felino africano conocido por su gran velocidad."),
    ("Panda gigante", "Giant panda", "Es un oso blanco y negro que se alimenta principalmente de bambú."),
    ("Ajolote", "Axolotl", "Es un anfibio mexicano capaz de regenerar sus extremidades."),
    ("Elefante africano", "African bush elephant", "Es un gran mamífero terrestre con trompa y grandes orejas."),
    ("Jirafa", "Giraffe", "Es un mamífero africano conocido por su largo cuello."),
    ("León", "Lion", "Es un felino social cuyos machos suelen tener melena."),
    ("Oso polar", "Polar bear", "Es un gran oso adaptado al hielo del Ártico."),
    ("Koala", "Koala", "Es un marsupial australiano que se alimenta de eucalipto."),
    ("Tigre", "Tiger", "Es un felino asiático de pelaje naranja con rayas oscuras."),
    ("Pingüino emperador", "Emperor penguin", "Es un ave marina antártica que no puede volar."),
)

FLAGS = (
    ("Francia", "Flag of France.svg", "Tres franjas verticales: azul, blanca y roja."),
    ("Italia", "Flag of Italy.svg", "Tres franjas verticales: verde, blanca y roja."),
    ("Japón", "Flag of Japan.svg", "Fondo blanco con un círculo rojo en el centro."),
    ("Canadá", "Flag of Canada.svg", "Una hoja de arce roja sobre una franja blanca entre dos rojas."),
    ("Brasil", "Flag of Brazil.svg", "Fondo verde con un rombo amarillo y un círculo azul."),
    ("México", "Flag of Mexico.svg", "Tres franjas verticales verde, blanca y roja con un águila en el centro."),
    ("Argentina", "Flag of Argentina.svg", "Franjas horizontales celestes y blanca con un sol en el centro."),
    ("Portugal", "Flag of Portugal.svg", "Campos verticales verde y rojo con un escudo."),
    ("Alemania", "Flag of Germany.svg", "Tres franjas horizontales: negra, roja y dorada."),
    ("Marruecos", "Flag of Morocco.svg", "Fondo rojo con una estrella verde de cinco puntas."),
)

QUESTION_ENTITIES = {
    "pirámides de guiza": "Great Pyramid of Giza",
    "pompeya": "Pompeii",
    "machu picchu": "Machu Picchu",
    "torre eiffel": "Eiffel Tower",
    "lago titicaca": "Lake Titicaca",
    "salar de uyuni": "Salar de Uyuni",
    "salto ángel": "Angel Falls",
    "kilimanjaro": "Mount Kilimanjaro",
    "desierto de atacama": "Atacama Desert",
    "celacanto": "Coelacanth",
    "pulpo": "Octopus",
    "mariposa monarca": "Monarch butterfly",
}


class TextExtractor(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data)


def plain_text(value):
    parser = TextExtractor()
    parser.feed(value or "")
    return html.unescape(" ".join(parser.parts)).strip()[:300]


def mediawiki_request(host, params):
    url = f"https://{host}/w/api.php?{urlencode(params)}"
    request = Request(url, headers={"User-Agent": "QuizLab/1.0 (local educational quiz)", "Accept": "application/json"})
    with urlopen(request, timeout=8) as response:
        return json.load(response)


def resolve_images(page_titles=(), file_titles=()):
    pages_to_files = {}
    files = set(file_titles)
    try:
        if page_titles:
            data = mediawiki_request("en.wikipedia.org", {
                "action": "query", "format": "json", "formatversion": "2", "redirects": "1",
                "prop": "pageimages", "piprop": "name", "titles": "|".join(dict.fromkeys(page_titles)),
            })
            for page in data.get("query", {}).get("pages", []):
                if page.get("pageimage"):
                    pages_to_files[page["title"].casefold()] = page["pageimage"]
                    files.add(page["pageimage"])
            for redirect in data.get("query", {}).get("redirects", []):
                target = pages_to_files.get(redirect["to"].casefold())
                if target:
                    pages_to_files[redirect["from"].casefold()] = target
        if not files:
            return {}, {}
        data = mediawiki_request("commons.wikimedia.org", {
            "action": "query", "format": "json", "formatversion": "2", "prop": "imageinfo",
            "iiprop": "url|extmetadata|mime", "iiurlwidth": "800",
            "titles": "|".join("File:" + name for name in files),
        })
        images = {}
        for page in data.get("query", {}).get("pages", []):
            if not page.get("imageinfo"):
                continue
            info = page["imageinfo"][0]
            metadata = info.get("extmetadata", {})
            license_name = plain_text(metadata.get("LicenseShortName", {}).get("value", ""))
            author = plain_text(metadata.get("Artist", {}).get("value", ""))
            license_url = metadata.get("LicenseUrl", {}).get("value", "")
            image_url = info.get("thumburl") or info.get("url", "")
            source_url = info.get("descriptionurl", "")
            if not license_url and license_name.casefold().startswith(("public domain", "cc0")):
                license_url = source_url
            supported_license = license_name.casefold().startswith(("cc by", "cc0", "public domain"))
            if (not supported_license or not author or not license_url or
                    urlparse(image_url).hostname not in ("upload.wikimedia.org", "thumb.wikimedia.org") or
                    urlparse(source_url).hostname != "commons.wikimedia.org" or
                    urlparse(license_url).scheme != "https"):
                continue
            images[page["title"][5:].replace("_", " ").casefold()] = {
                "url": image_url,
                "source": source_url,
                "author": author,
                "license": license_name,
                "license_url": license_url,
            }
        return pages_to_files, images
    except (OSError, ValueError, KeyError, TypeError):
        return {}, {}


def add_relevant_images(questions):
    selected = []
    for question in questions:
        text = question["question"].casefold()
        selected.append(next((page for keyword, page in QUESTION_ENTITIES.items() if keyword in text), None))
    pages, images = resolve_images([page for page in selected if page])
    result = []
    for question, page in zip(questions, selected):
        item = dict(question)
        filename = pages.get(page.casefold()) if page else None
        if filename:
            item["image"] = images.get(filename.replace("_", " ").casefold())
        item["image_subject"] = page
        result.append(item)
    return result


def build_visual_quiz(style, count):
    if style == "banderas":
        entities = FLAGS
        pages, images = resolve_images(file_titles=[item[1] for item in entities])
    else:
        entities = PLACES if style == "lugares" else ANIMALS
        pages, images = resolve_images(page_titles=[item[1] for item in entities])
    verified = []
    if style == "fotos":
        for item in entities:
            filename = pages.get(item[1].casefold())
            if filename and images.get(filename.replace("_", " ").casefold()):
                verified.append(item)
    if style == "fotos" and len(verified) >= 4:
        chosen = random.sample(verified, min(count, len(verified)))
        if len(chosen) < count:
            chosen += random.sample([item for item in entities if item not in chosen], count - len(chosen))
    else:
        chosen = random.sample(entities, count)
    questions = []
    for item in chosen:
        option_pool = verified if style == "fotos" and item in verified and len(verified) >= 4 else entities
        distractors = random.sample([other for other in option_pool if other != item], 3)
        options = [item, *distractors]
        random.shuffle(options)
        answer = "ABCD"[options.index(item)]
        options_text = {letter: option[0] for letter, option in zip("ABCD", options)}
        if style == "banderas":
            image = images.get(item[1].casefold())
            question = "¿A qué país pertenece esta bandera?"
            fallback = item[2]
            if not image:
                question = "¿A qué país pertenece la bandera descrita?"
        else:
            filename = pages.get(item[1].casefold())
            image = images.get(filename.replace("_", " ").casefold()) if filename else None
            question = "¿Qué lugar aparece en la imagen?" if style == "lugares" else "¿Qué animal aparece en la imagen?"
            fallback = item[2]
            if not image:
                question = "¿Qué lugar describe esta pista?" if style == "lugares" else "¿Qué animal describe esta pista?"
        item_data = {
            "topic": "Geografía" if style in ("lugares", "banderas") else "Biología",
            "question": question, "options": options_text, "answer": answer,
            "image": image, "fallback": fallback, "image_subject": item[0],
            "type": style,
        }
        if style == "fotos":
            option_images = {}
            for letter, option in zip("ABCD", options):
                filename = pages.get(option[1].casefold())
                option_images[letter] = images.get(filename.replace("_", " ").casefold()) if filename else None
            if all(option_images.values()):
                item_data.update({"question": f"¿Qué imagen muestra un {item[0].lower()}?", "image": None, "option_images": option_images})
            else:
                item_data.update({"question": "¿Qué animal describe esta pista?", "image": None})
        questions.append(item_data)
    return questions