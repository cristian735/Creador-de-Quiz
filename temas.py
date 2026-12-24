"""Banco español compartido por los generadores y el juego."""
from pathlib import Path
import random
from retos import retos

REFERENCES = {
    "geo": "https://worldcapitals.com/capitals/",
    "es": "https://www.ine.es/",
    "unesco": "https://whc.unesco.org/en/list/",
    "currency": "https://www.six-group.com/en/products-services/financial-information/data-standards.html",
    "iana": "https://www.iana.org/domains/root/db",
    "film": "https://www.bfi.org.uk/",
    "art": "https://artsandculture.google.com/",
    "ency": "https://www.britannica.com/",
    "games": "https://www.mobygames.com/",
    "chem": "https://periodic-table.rsc.org/",
    "si": "https://www.bipm.org/en/measurement-units",
    "body": "https://medlineplus.gov/spanish/anatomy.html",
    "animals": "https://animaldiversity.org/",
    "web": "https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Elements",
    "sport": "https://www.olympics.com/en/sports/",
    "olympic": "https://www.olympedia.org/editions/results",
    "food": "https://www.tasteatlas.com/",
    "music": "https://www.si.edu/spotlight/musical-instruments",
    "chess": "https://www.chess.com/terms",
    "dict": "https://www.wordreference.com/",
    "jp": "https://jisho.org/",
    "roman": "https://www.britannica.com/topic/Roman-numeral",
}


def load():
    lines = (Path(__file__).parent/"data"/"temas.txt").read_text("utf8").splitlines()
    banks, groups = {}, {}
    def register(group, title, direct, inverse, ref, pairs):
        size = len(pairs)
        if (title in banks or size < 25 or any(len(row)!=2 or not all(row) for row in pairs)
                or any(len({row[k].casefold() for row in pairs})!=size for k in (0,1))):
            raise ValueError(f"Banco de preguntas incorrecto: {title}")
        banks[title] = (pairs, (direct, inverse), REFERENCES[ref])
        groups.setdefault(group, []).append(title)

    for i in range(0, len(lines), 2):
        group, title, direct, inverse, ref = lines[i].split("|")
        pairs = [row.split("=") for row in lines[i+1].split("|")]
        register(group, title, direct, inverse, ref, pairs)
    for bank in retos():
        register(*bank)
    return banks, groups


BANKS, GROUPS = load()
SURPRISE = "Reto sorpresa"
GROUPS = {"Variados": [SURPRISE], **GROUPS}
TOPICS = (SURPRISE, *BANKS)
LEVELS = ("facil", "medio", "dificil")


def generate(topic, count, level, used=(), options=4):
    if topic == SURPRISE:
        rows = []
        seen = set(used)
        while len(rows) < count:
            before = len(rows)
            for name in random.sample(list(BANKS), len(BANKS)):
                rank = round(2*len(rows)/max(1,count-1))
                difficulty = LEVELS[rank] if level=="auto" else level
                item = generate(name,1,difficulty,seen,options)[0]
                if item["key"] not in seen:
                    rows.append(item)
                    seen.add(item["key"])
                if len(rows)==count:
                    break
            if before == len(rows):
                raise ValueError("No quedan suficientes preguntas inéditas en el banco.")
        return rows
    pairs, prompts, reference = BANKS[topic]
    # Las dos direcciones comparten una clave para no anticipar la solución.
    keys = [f"tema:{topic}:{left}" for left, _ in pairs]
    indices = list(range(len(pairs)))
    random.shuffle(indices)
    if level != "auto":
        rank = LEVELS.index(level)
        indices.sort(key=lambda i: (keys[i] in used, abs(i*3//len(pairs)-rank)))
    else:
        indices.sort(key=lambda i: keys[i] in used)
    if count>len(pairs):
        second = indices.copy()
        random.shuffle(second)
        if second[0]==indices[-1]:
            second.reverse()
        indices += second
    result = []
    for pos, index in enumerate(indices[:count]):
        rank = round(2*pos/max(1,count-1)) if level=="auto" else LEVELS.index(level)
        reverse = int(pos>=len(pairs)) if count>len(pairs) else random.randrange(2)
        clue, answer = pairs[index][::(-1 if reverse else 1)]
        others = [i for i in range(len(pairs)) if i!=index]
        random.shuffle(others)
        # En difícil se priorizan conceptos contiguos en la lista temática.
        if rank==2:
            others.sort(key=lambda i: abs(i-index))
        choices = [pairs[i][1-reverse] for i in others[:options-1]]
        choices.insert(random.randrange(options),answer)
        left,right = pairs[index]
        note = f"{left} → {right}"
        if len(note)>75:
            note = f"Respuesta correcta · {answer}" if len(answer)<54 else f"Concepto · {clue}"
        result.append(dict(key=keys[index], topic=topic, prompt=prompts[reverse].format(clue),
                           answer=answer, options=choices, level=rank,
                           source=reference, note=note, art=None))
    return result


def classic(topic, count, difficulty, used=()):
    questions = []
    for item in generate(topic,count,difficulty,used):
        choices = dict(zip("ABCD", item["options"]))
        questions.append(dict(topic=item["topic"], difficulty=difficulty, question=item["prompt"],
                              options=choices, answer="ABCD"[item["options"].index(item["answer"])],
                              explanation=item["note"], key=item["key"]))
    return questions
