import html
import json
import random
from pathlib import Path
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

FLAGS_BY_DIFFICULTY = {
    "facil": (
        ("España", "Flag of Spain.svg", "Tres franjas horizontales roja, amarilla y roja, con un escudo.", "conocida"),
        ("Francia", "Flag of France.svg", "Tres franjas verticales: azul, blanca y roja.", "conocida"),
        ("Italia", "Flag of Italy.svg", "Tres franjas verticales: verde, blanca y roja.", "conocida"),
        ("Alemania", "Flag of Germany.svg", "Tres franjas horizontales: negra, roja y dorada.", "conocida"),
        ("Reino Unido", "Flag of the United Kingdom.svg", "Cruces rojas y blancas sobre fondo azul.", "conocida"),
        ("Estados Unidos", "Flag of the United States.svg", "Estrellas blancas en un recuadro azul y franjas rojas y blancas.", "conocida"),
        ("Japón", "Flag of Japan.svg", "Un círculo rojo sobre fondo blanco.", "conocida"),
        ("China", "Flag of the People's Republic of China.svg", "Fondo rojo con estrellas amarillas en la esquina.", "conocida"),
        ("Brasil", "Flag of Brazil.svg", "Fondo verde, rombo amarillo y círculo azul.", "conocida"),
        ("México", "Flag of Mexico.svg", "Tres franjas verticales verde, blanca y roja con un águila.", "conocida"),
        ("Argentina", "Flag of Argentina.svg", "Franjas horizontales celeste, blanca y celeste con un sol.", "conocida"),
        ("Portugal", "Flag of Portugal.svg", "Campos verticales verde y rojo con un escudo.", "conocida"),
        ("Canadá", "Flag of Canada.svg", "Una hoja de arce roja entre dos franjas rojas.", "conocida"),
        ("Grecia", "Flag of Greece.svg", "Cruz blanca sobre un recuadro azul y franjas azules y blancas.", "conocida"),
        ("Suecia", "Flag of Sweden.svg", "Una cruz amarilla sobre fondo azul.", "conocida"),
        ("Suiza", "Flag of Switzerland.svg", "Una cruz blanca sobre fondo rojo.", "conocida"),
        ("Bélgica", "Flag of Belgium.svg", "Tres franjas verticales: negra, amarilla y roja.", "conocida"),
        ("Países Bajos", "Flag of the Netherlands.svg", "Tres franjas horizontales: roja, blanca y azul.", "conocida"),
        ("India", "Flag of India.svg", "Tres franjas horizontales naranja, blanca y verde con una rueda azul.", "conocida"),
        ("Australia", "Flag of Australia.svg", "Fondo azul con estrellas y una bandera pequeña en la esquina.", "conocida"),
        ("Turquía", "Flag of Turkey.svg", "Media luna y estrella blancas sobre fondo rojo.", "conocida"),
        ("Egipto", "Flag of Egypt.svg", "Tres franjas horizontales roja, blanca y negra con un emblema dorado.", "conocida"),
        ("Marruecos", "Flag of Morocco.svg", "Una estrella verde sobre fondo rojo.", "conocida"),
        ("Sudáfrica", "Flag of South Africa.svg", "Una forma en Y con verde, amarillo, negro, rojo, azul y blanco.", "conocida"),
    ),
    "medio": (
        ("Corea del Sur", "Flag of South Korea.svg", "Fondo blanco, un círculo rojo y azul y cuatro símbolos negros.", "medio"),
        ("Israel", "Flag of Israel.svg", "Dos franjas azules y una estrella de seis puntas sobre fondo blanco.", "medio"),
        ("Chile", "Flag of Chile.svg", "Recuadro azul con una estrella blanca, franja blanca y franja roja.", "medio"),
        ("Perú", "Flag of Peru.svg", "Tres franjas verticales: roja, blanca y roja.", "medio"),
        ("Cuba", "Flag of Cuba.svg", "Franjas azules y blancas con un triángulo rojo y una estrella.", "medio"),
        ("Tailandia", "Flag of Thailand.svg", "Cinco franjas horizontales rojas, blancas y azul.", "medio"),
        ("Vietnam", "Flag of Vietnam.svg", "Una estrella amarilla sobre fondo rojo.", "medio"),
        ("Filipinas", "Flag of the Philippines.svg", "Triángulo blanco con un sol y estrellas, y campos azul y rojo.", "medio"),
        ("Arabia Saudí", "Flag of Saudi Arabia.svg", "Fondo verde con una inscripción blanca y una espada.", "medio"),
        ("Emiratos Árabes Unidos", "Flag of the United Arab Emirates.svg", "Franja vertical roja y tres franjas verde, blanca y negra.", "medio"),
        ("Austria", "Flag of Austria.svg", "Tres franjas horizontales: roja, blanca y roja.", "medio"),
        ("Hungría", "Flag of Hungary.svg", "Tres franjas horizontales: roja, blanca y verde.", "medio"),
        ("Chequia", "Flag of the Czech Republic.svg", "Triángulo azul y franjas horizontales blanca y roja.", "medio"),
        ("Ucrania", "Flag of Ukraine.svg", "Dos franjas horizontales: azul y amarilla.", "medio"),
        ("Pakistán", "Flag of Pakistan.svg", "Franja blanca y campo verde con media luna y estrella.", "medio"),
        ("Bangladés", "Flag of Bangladesh.svg", "Un círculo rojo desplazado sobre fondo verde.", "medio"),
        ("Malasia", "Flag of Malaysia.svg", "Creciente amarillo sobre azul y franjas rojas y blancas.", "medio"),
        ("Singapur", "Flag of Singapore.svg", "Media luna y cinco estrellas blancas sobre rojo, con una franja blanca.", "medio"),
        ("Jamaica", "Flag of Jamaica.svg", "Una cruz amarilla que divide campos verdes y negros.", "medio"),
        ("Catar", "Flag of Qatar.svg", "Franja blanca dentada y campo granate.", "medio"),
        ("Kazajistán", "Flag of Kazakhstan.svg", "Fondo celeste con un sol, un águila y un dibujo vertical.", "medio"),
        ("República Dominicana", "Flag of the Dominican Republic.svg", "Cruz blanca que divide campos azules y rojos, con un escudo.", "medio"),
        ("Croacia", "Flag of Croatia.svg", "Tres franjas horizontales roja, blanca y azul con un escudo.", "medio"),
        ("Camboya", "Flag of Cambodia.svg", "Franja central roja con un templo blanco y franjas azules.", "medio"),
    ),
    "dificil": (
        ("Irlanda", "Flag of Ireland.svg", "Tres franjas verticales: verde, blanca y naranja.", "vertical-verde"),
        ("Costa de Marfil", "Flag of Ivory Coast.svg", "Tres franjas verticales: naranja, blanca y verde.", "vertical-verde"),
        ("Chad", "Flag of Chad.svg", "Tres franjas verticales: azul, amarilla y roja.", "vertical-azul"),
        ("Rumanía", "Flag of Romania.svg", "Tres franjas verticales: azul, amarilla y roja.", "vertical-azul"),
        ("Andorra", "Flag of Andorra.svg", "Tres franjas verticales azul, amarilla y roja con un escudo.", "vertical-azul"),
        ("Malí", "Flag of Mali.svg", "Tres franjas verticales: verde, amarilla y roja.", "panafricana"),
        ("Senegal", "Flag of Senegal.svg", "Tres franjas verticales verde, amarilla y roja con una estrella.", "panafricana"),
        ("Guinea", "Flag of Guinea.svg", "Tres franjas verticales: roja, amarilla y verde.", "panafricana"),
        ("Camerún", "Flag of Cameroon.svg", "Tres franjas verticales verde, roja y amarilla con una estrella.", "panafricana"),
        ("Benín", "Flag of Benin.svg", "Franja vertical verde y dos franjas horizontales amarilla y roja.", "panafricana"),
        ("Ghana", "Flag of Ghana.svg", "Tres franjas horizontales roja, amarilla y verde con una estrella negra.", "panafricana"),
        ("Mónaco", "Flag of Monaco.svg", "Dos franjas horizontales: roja y blanca.", "roja-blanca"),
        ("Indonesia", "Flag of Indonesia.svg", "Dos franjas horizontales: roja y blanca.", "roja-blanca"),
        ("Polonia", "Flag of Poland.svg", "Dos franjas horizontales: blanca y roja.", "roja-blanca"),
        ("Noruega", "Flag of Norway.svg", "Cruz azul y blanca sobre fondo rojo.", "nordica"),
        ("Islandia", "Flag of Iceland.svg", "Cruz roja y blanca sobre fondo azul.", "nordica"),
        ("Dinamarca", "Flag of Denmark.svg", "Cruz blanca sobre fondo rojo.", "nordica"),
        ("Finlandia", "Flag of Finland.svg", "Cruz azul sobre fondo blanco.", "nordica"),
        ("Colombia", "Flag of Colombia.svg", "Franja amarilla ancha y franjas azul y roja.", "andina"),
        ("Ecuador", "Flag of Ecuador.svg", "Franja amarilla ancha, franjas azul y roja y un escudo.", "andina"),
        ("Venezuela", "Flag of Venezuela.svg", "Tres franjas horizontales amarilla, azul y roja con estrellas.", "andina"),
        ("Guatemala", "Flag of Guatemala.svg", "Tres franjas verticales celeste, blanca y celeste con un escudo.", "centroamerica"),
        ("El Salvador", "Flag of El Salvador.svg", "Tres franjas horizontales azul, blanca y azul con un escudo.", "centroamerica"),
        ("Honduras", "Flag of Honduras.svg", "Tres franjas horizontales azul, blanca y azul con cinco estrellas.", "centroamerica"),
        ("Nicaragua", "Flag of Nicaragua.svg", "Tres franjas horizontales azul, blanca y azul con un triángulo.", "centroamerica"),
        ("Costa Rica", "Flag of Costa Rica.svg", "Franja roja central entre blancas y azules, con un escudo.", "centroamerica"),
        ("Nueva Zelanda", "Flag of New Zealand.svg", "Fondo azul, estrellas rojas y una bandera pequeña en la esquina.", "canton"),
        ("Fiyi", "Flag of Fiji.svg", "Fondo azul, un escudo y una bandera pequeña en la esquina.", "canton"),
        ("Eslovenia", "Flag of Slovenia.svg", "Tres franjas horizontales blanca, azul y roja con un escudo.", "balcan"),
        ("Eslovaquia", "Flag of Slovakia.svg", "Tres franjas horizontales blanca, azul y roja con un escudo doble.", "balcan"),
        ("Serbia", "Flag of Serbia.svg", "Tres franjas horizontales roja, azul y blanca con un escudo.", "balcan"),
        ("Bulgaria", "Flag of Bulgaria.svg", "Tres franjas horizontales: blanca, verde y roja.", "balcan"),
        ("Albania", "Flag of Albania.svg", "Un águila negra de dos cabezas sobre fondo rojo.", "balcan"),
        ("Kenia", "Flag of Kenya.svg", "Franjas negra, roja y verde separadas por blanco, con un escudo.", "africa-este"),
        ("Etiopía", "Flag of Ethiopia.svg", "Tres franjas horizontales verde, amarilla y roja con un emblema.", "africa-este"),
        ("Uganda", "Flag of Uganda.svg", "Seis franjas horizontales y un círculo blanco con un ave.", "africa-este"),
        ("Tanzania", "Flag of Tanzania.svg", "Una banda negra y amarilla que cruza campos verde y azul.", "africa-este"),
    ),
}
FLAGS = tuple(flag for level in FLAGS_BY_DIFFICULTY.values() for flag in level)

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


LOCAL_IMAGES = json.loads((Path(__file__).parent / "data" / "visuals.json").read_text(encoding="utf-8"))
LOCAL_URLS = frozenset(record["url"] for record in LOCAL_IMAGES.values())


def resolve_images(page_titles=(), file_titles=()):
    pages = {name.casefold(): name for name in page_titles if name in LOCAL_IMAGES}
    images = {name.replace("_", " ").casefold(): LOCAL_IMAGES[name]
              for name in (*page_titles, *file_titles) if name in LOCAL_IMAGES}
    missing_pages = [name for name in page_titles if name not in LOCAL_IMAGES]
    missing_files = [name for name in file_titles if name not in LOCAL_IMAGES]
    if missing_pages or missing_files:
        remote_pages, remote_images = _remote_images(missing_pages, missing_files)
        pages.update(remote_pages)
        images.update(remote_images)
    return pages, images


def _remote_images(page_titles, file_titles):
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
        images = {}
        file_names = list(files)
        for start in range(0, len(file_names), 40):
            data = mediawiki_request("commons.wikimedia.org", {
                "action": "query", "format": "json", "formatversion": "2", "redirects": "1",
                "prop": "imageinfo", "iiprop": "url|extmetadata|mime", "iiurlwidth": "800",
                "titles": "|".join("File:" + name for name in file_names[start:start + 40]),
            })
            aliases = {}
            for item in data.get("query", {}).get("redirects", []) + data.get("query", {}).get("normalized", []):
                aliases.setdefault(item["to"], set()).add(item["from"])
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
                record = {
                    "url": image_url,
                    "source": source_url,
                    "author": author,
                    "license": license_name,
                    "license_url": license_url,
                }
                titles = {page["title"], *aliases.get(page["title"], ())}
                for title in titles:
                    images[title[5:].replace("_", " ").casefold()] = record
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


def _image_for_file(images, filename):
    return images.get(filename.replace("_", " ").casefold())


def _flag_distractors(item, pool, prefer_same):
    others = [other for other in pool if other[0] != item[0]]
    preferred = [other for other in others if (other[3] == item[3]) == prefer_same]
    remainder = [other for other in others if other not in preferred]
    random.shuffle(preferred)
    random.shuffle(remainder)
    return (preferred + remainder)[:3]


def build_flag_quiz(count, difficulty="medio"):
    if difficulty not in FLAGS_BY_DIFFICULTY:
        difficulty = "medio"
    pool = list(FLAGS_BY_DIFFICULTY[difficulty])
    if count > len(pool) or len(pool) < 4:
        raise ValueError("No hay suficientes banderas para este nivel.")
    _, images = resolve_images(file_titles=[item[1] for item in pool])
    questions = []
    for item in random.sample(pool, count):
        options = [item, *_flag_distractors(item, pool, difficulty == "dificil")]
        random.shuffle(options)
        answer = "ABCD"[options.index(item)]
        option_records = {
            letter: _image_for_file(images, option[1]) for letter, option in zip("ABCD", options)
        }
        use_answer_images = difficulty == "dificil" or (difficulty == "medio" and random.random() < 0.5)
        question_image = _image_for_file(images, item[1])
        option_images = option_records if use_answer_images and all(option_records.values()) else None
        if option_images:
            question = f"¿Qué bandera corresponde a {item[0]}?"
            question_image = None
        else:
            question = "¿A qué país pertenece esta bandera?" if question_image else "¿A qué país pertenece la bandera descrita?"
        question_data = {
            "topic": "Geografía",
            "question": question,
            "options": {letter: option[0] for letter, option in zip("ABCD", options)},
            "answer": answer,
            "image": question_image,
            "fallback": item[2],
            "image_subject": item[0],
            "type": "banderas",
            "difficulty": difficulty,
            "explanation": f"La bandera corresponde a {item[0]}.",
        }
        if option_images:
            question_data["option_images"] = option_images
        questions.append(question_data)
    return questions


def build_visual_quiz(style, count, difficulty="medio"):
    if style == "banderas":
        return build_flag_quiz(count, difficulty)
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


# Datos vinculados al sujeto de la fotografía, sin depender de palabras clave.
LANDMARKS = {
    "Torre Eiffel": ("Francia", "¿Para qué evento se construyó esta torre?", "Exposición Universal de 1889|Juegos de 1924|Mundial de 1998|Revolución de 1789"),
    "Coliseo": ("Italia", "¿Quién inauguró este anfiteatro?", "Tito|Julio César|Nerón|Augusto"),
    "Machu Picchu": ("Perú", "¿Qué civilización construyó esta ciudadela?", "Inca|Maya|Mexica|Olmeca"),
    "Taj Mahal": ("India", "¿Qué función original tuvo este edificio?", "Mausoleo|Fortaleza|Biblioteca|Teatro"),
    "Gran Muralla China": ("China", "¿Qué dinastía construyó gran parte del muro que se conserva?", "Ming|Tudor|Borbón|Romanov"),
    "Estatua de la Libertad": ("Estados Unidos", "¿Qué país regaló esta estatua?", "Francia|Italia|España|Alemania"),
    "Sagrada Familia": ("España", "¿Qué arquitecto dio a este templo su diseño más conocido?", "Gaudí|Calatrava|Foster|Gehry"),
    "Ópera de Sídney": ("Australia", "¿En qué década se inauguró este edificio?", "1970|1930|1950|1990"),
    "Cristo Redentor": ("Brasil", "¿En qué siglo se inauguró este monumento?", "XX|XVIII|XIX|XXI"),
    "Stonehenge": ("Reino Unido", "¿En qué etapa empezó a construirse este monumento?", "Neolítico|Edad Media|Renacimiento|Imperio romano"),
}

ANIMAL_FACTS = {
    "Guepardo": ("¿Qué habilidad destaca en este felino?", "Velocidad en tierra|Vuelo|Ecolocalización|Respiración branquial"),
    "Panda gigante": ("¿Qué planta domina su dieta?", "Bambú|Eucalipto|Pino|Trigo"),
    "Ajolote": ("¿A qué grupo pertenece este animal?", "Anfibios|Peces|Reptiles|Moluscos"),
    "Elefante africano": ("¿Qué dientes forman sus colmillos?", "Incisivos|Caninos|Molares|Premolares"),
    "Jirafa": ("¿Cuántas vértebras cervicales tiene normalmente?", "7|12|18|24"),
    "León": ("¿Cómo se clasifica por su alimentación?", "Carnívoro|Herbívoro|Frugívoro|Nectarívoro"),
    "Oso polar": ("¿De qué color es su piel bajo el pelaje?", "Negra|Blanca|Rosa|Amarilla"),
    "Koala": ("¿Qué hojas son la base de su alimentación?", "Eucalipto|Bambú|Olivo|Roble"),
    "Tigre": ("¿Qué ventaja le dan sus rayas al cazar?", "Camuflaje|Mayor velocidad|Mejor oído|Visión nocturna"),
    "Pingüino emperador": ("¿Quién incuba el huevo de esta especie?", "El macho|La hembra|Ambos por turnos|Otra especie"),
}


def illustrated_questions(topic, count, difficulty):
    subjects = ("Historia", "Geografía", "Biología", "Lengua", "Matemáticas")
    if topic == "Mezcla general":
        pool = [q for subject in subjects for q in illustrated_questions(subject, count, difficulty)]
        random.shuffle(pool)
        return list({q["image"]["url"]: q for q in pool}.values())[:count]

    entities = PLACES if topic in ("Historia", "Geografía") else ANIMALS
    result = []
    numbers = random.sample(range(3, {"facil": 13, "medio": 24, "dificil": 52}[difficulty]), count)
    for number, (name, page, _) in zip(numbers, random.sample(entities, count)):
        if topic == "Geografía":
            prompt = "¿En qué país se encuentra este monumento?"
            country = LANDMARKS[name][0]
            options = [country, *random.sample([c for c, _, _ in LANDMARKS.values() if c != country], 3)]
        elif topic in ("Historia", "Biología"):
            prompt, choices = LANDMARKS[name][1:] if topic == "Historia" else ANIMAL_FACTS[name]
            options = choices.split("|")
        elif topic == "Lengua":
            word = name.lower().split()[0]
            prompt = f"¿Cuántas sílabas tiene «{word}»?"
            syllables = {"guepardo": 3, "panda": 2, "ajolote": 4, "elefante": 4, "jirafa": 3,
                         "león": 2, "oso": 2, "koala": 3, "tigre": 2, "pingüino": 3}
            answer = str(syllables[word])
            options = [answer, *[n for n in "1234" if n != answer]]
        else:
            legs = 2 if name == "Pingüino emperador" else 4
            prompt = f"¿Cuántas patas suman {number} ejemplares de esta especie?"
            options = [str(number * legs + delta) for delta in (0, -2, 2, 4)]
        correct = options[0]
        random.shuffle(options)
        result.append({
            "topic": topic, "difficulty": difficulty, "type": "imagenes",
            "question": prompt, "options": dict(zip("ABCD", options)),
            "answer": "ABCD"[options.index(correct)],
            "image": LOCAL_IMAGES[page], "image_subject": name,
        })
    return result
