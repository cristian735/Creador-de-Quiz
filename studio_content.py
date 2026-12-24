"""Bancos bilingües del estudio. Cada ficha conserva su evidencia."""
import json
import temas
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CAT = json.loads((ROOT / "data/visuals.json").read_text("utf8"))
NASA = "https://science.nasa.gov/solar-system/planets/"
PLANETS = ["Mercurio Venus Tierra Marte Júpiter Saturno Urano Neptuno".split(),
           "Mercury Venus Earth Mars Jupiter Saturn Uranus Neptune".split()]
FLAGS = [
    ("Spain","España","Tres franjas, con la central más ancha.","Three stripes with a wider middle band."),
    ("France","Francia","El azul queda junto al asta.","Blue is next to the pole."),
    ("Japan","Japón","El círculo rojo representa el Sol.","The red disc represents the Sun."),
    ("Canada","Canadá","La hoja central es de arce.","The central leaf is a maple leaf."),
    ("Italy","Italia","Verde junto al asta y rojo en el extremo.","Green at the pole and red at the far end."),
    ("Germany","Alemania","Negro arriba y dorado abajo.","Black on top and gold at the bottom."),
    ("Brazil","Brasil","Un rombo amarillo enmarca el círculo azul.","A yellow diamond frames the blue disc."),
    ("Argentina","Argentina","El Sol de Mayo ocupa el centro.","The Sun of May is in the middle."),
    ("Sweden","Suecia","La cruz amarilla se desplaza hacia el asta.","The yellow cross is offset towards the pole."),
    ("Switzerland","Suiza","El formato nacional es cuadrado.","The national flag is square."),
    ("Greece","Grecia","Cuenta las nueve franjas horizontales.","Count the nine horizontal stripes."),
    ("Portugal","Portugal","La zona verde es menor que la roja.","The green area is smaller than the red one."),
    ("Mexico","México","El escudo central la distingue de la italiana.","The central emblem sets it apart from Italy’s flag."),
]


def generate(c, used):
    en = c["lang"] == "en"
    count = c["count"]
    if c["topic"] in temas.TOPICS:
        level = "auto" if c["level"] == "auto" else temas.LEVELS[int(c["level"])]
        rows = temas.generate(c["topic"],count,level,used,c["options"])
        if any(q["key"] in used for q in rows):
            raise ValueError("Quedan pocas preguntas inéditas. Reduce la cantidad o cambia de tema.")
        return rows
    pool = []
    topics = ["math", "space", "flags"] if c["topic"] == "mix" else [c["topic"]]

    def add(key, prompt, answer, choices, note, level, source="", art=None):
        if key in used:
            return
        options = random.sample(sorted(set(choices) - {answer}), c["options"] - 1)
        options.insert(random.randrange(c["options"]), answer)
        pool.append(dict(key=key, prompt=prompt, answer=answer, options=options,
                         note=note, level=level, source=source, art=art))

    if "space" in topics:
        names = PLANETS[en]
        for i, name in enumerate(names):
            n = i + 1
            near = i - 1 if i else 1
            prompt = (f"Which planet is number {n} from the Sun?" if en else
                      f"¿Qué planeta ocupa el puesto {n} desde el Sol?")
            note = (["Mercury comes before Venus.", "Mercurio va antes de Venus."][not en] if not i
                    else (f"{name} comes just after {names[near]}." if en else
                          f"{name} va justo después de {names[near]}."))
            add(f"space{i}", prompt, name, names, note, min(2, i//3), NASA, n)
    if "flags" in topics:
        names = [f[not en] for f in FLAGS]
        for i, flag in enumerate(FLAGS):
            asset = CAT[f"Flag of {flag[0]}.svg"]
            if asset["license"] not in ("CC0", "Public domain") or not asset["author"]:
                raise ValueError("Revisa los créditos de la bandera.")
            add(f"flag{i}", "Which country flies this flag?" if en else "¿De qué país es esta bandera?",
                names[i], names, flag[2+en], min(2, i//4), asset["source"], asset)
    if "math" in topics:
        for i in range(120):
            level = i % 3
            a, b = random.randint(3, 19), random.randint(2, 9)
            x = [a+b, a*b, (a+b)*b][level]
            expr = [f"{a} + {b}", f"{a} × {b}", f"({a} + {b}) × {b}"][level]
            step = [f"{x} − {b} = {a}", f"{x} ÷ {b} = {a}", f"{a+b} × {b} = {x}"][level]
            if [x-b, x/b, x/b-b][level] != a:
                raise ValueError("Operación incorrecta")
            note = (("Simplify" if en else "Simplifica") if level==2 else ("Check" if en else "Comprueba"))
            add(expr, expr + " = ?", str(x), [str(x+d) for d in (-3,-2,-1,1,2,3)],
                f"{note} · {step}", level)
    pool = list({q["key"]: q for q in pool}.values())
    random.shuffle(pool)
    if c["level"] != "auto":
        pool = [q for q in pool if q["level"] == int(c["level"])]
    result = []
    for i in range(count):
        group = [q for q in pool if q["key"].startswith(topics[i%len(topics)][:1])]
        if topics[i%len(topics)] == "math":
            group = [q for q in pool if not q["source"]]
        group = group or pool
        if not group:
            raise ValueError("Faltan preguntas inéditas. Reduce la cantidad, cambia de nivel o mezcla temas.")
        target = round(2*i/max(1,count-1))
        item = min(group, key=lambda q: abs(q["level"]-target))
        pool.remove(item)
        result.append(item)
    return sorted(result, key=lambda q:q["level"])
