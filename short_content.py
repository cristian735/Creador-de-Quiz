import json
import random
from urllib.request import Request, urlopen
import temas
from quiz_content import ANIMALS, FLAGS, PLACES, LOCAL_IMAGES
from short_engine import MODES

FORMATS = ["Progresivo","Animal","País","Emojis","Verdadero o falso","Imagen misteriosa","Trampa","Inglés","Tres pistas","Mixto"]
CLUES = ["Soy un felino|Tengo manchas|Corro a gran velocidad","Soy un oso|Vivo en China|Como bambú",
         "Soy un anfibio|Vivo en México|Regenero mis patas","Tengo grandes orejas|Vivo en África|Tengo trompa",
         "Tengo manchas|Como hojas|Mi cuello es larguísimo","Soy un felino|Vivo en manada|El macho tiene melena",
         "Soy un oso|Vivo en el Ártico|Mi pelaje parece blanco","Soy marsupial|Vivo en Australia|Como eucalipto",
         "Soy un felino|Vivo en Asia|Tengo rayas negras","Soy un ave|No puedo volar|Crío sobre el hielo antártico"]
RIDDLES = [
    ("Adelantas al segundo. ¿En qué puesto vas?","Segundo","Primero","Tercero","Ocupas su puesto"),
    ("¿Cuántos meses tienen al menos 28 días?","12","1","11","Todos llegan al día 28"),
    ("Dos padres y dos hijos. ¿Cuántas personas como mínimo?","3","4","5","Abuelo, padre e hijo"),
    ("¿Cuántas veces puedes restar 5 de 25?","Una","Cinco","Cuatro","Después restas de 20"),
    ("¿Cuántas caras tiene un cubo sin pintar?","6","8","12","El color no cambia las caras"),
    ("Un reloj da 3 golpes en 2 s. Al mismo ritmo, ¿cuánto tarda en dar 6?","5 s","4 s","6 s","Seis golpes dejan cinco intervalos"),
    ("¿Qué pesa más, un kilo de plumas o uno de hierro?","Pesan igual","El hierro","Las plumas","Ambos pesan un kilo"),
    ("¿Cuántos números del 1 al 20 contienen un 9?","2","1","3","Son el 9 y el 19"),
    ("Una vela dura 2 h. Enciendes 3 iguales a la vez. ¿Cuánto duran?","2 h","6 h","4 h","Se consumen a la vez")]
EMOJI = ["☀️🌻|Girasol","🌧☂|Paraguas","👁🐟|Ojo de pez","🌊🐴|Caballito de mar","🗽🍎|Nueva York","🐝🍯|Miel","🌙🐺|Hombre lobo","✋🔥|Jugar con fuego","🐟❄|Pescado congelado","⚽👟|Fútbol"]
EXTRA = ["Trabajo en un hospital|Atiendo pacientes|Realizo operaciones|Cirujano","Tengo agujas|No coso|Marco las horas|Reloj",
         "Soy un país|Estoy en Asia|Mi capital es Tokio|Japón","Nací en Varsovia|Estudié la radiactividad|Gané dos Nobel|Marie Curie",
         "Tengo hojas|Tengo lomo|Me lees|Libro","Trabajo con harina|Uso un horno|Preparo barras de pan|Panadero",
         "Soy un país|Estoy en Europa|Mi capital es Roma|Italia","Tengo teclas|Tengo cuerdas|Tengo pedales|Piano",
         "Soy un objeto|Tengo dos ruedas|Avanzo al pedalear|Bicicleta"]


def special(fmt):
    pool = []
    def add(key,prompt,answer,choices,note,**extra):
        pool.append(dict(key=key,prompt=prompt,answer=answer,options=[answer,*random.sample([x for x in choices if x!=answer],2)],
                         note=note,topic=fmt,level=min(2,len(pool)//3),**extra))
    if fmt=="Trampa":
        for prompt,x,y,z,note in RIDDLES:
            add(prompt,prompt,x,[y,z],note)
    elif fmt in ("Animal","Imagen misteriosa","País"):
        items = ANIMALS if fmt=="Animal" else PLACES if fmt=="Imagen misteriosa" else FLAGS
        for i,item in enumerate(items):
            x,page,note = item[:3]
            prompt = {"Animal":"¿Qué animal soy?","País":"¿De qué país es la bandera?","Imagen misteriosa":"¿Qué lugar se esconde?"}[fmt]
            add(page,prompt,x,[r[0] for r in items],note,pic=LOCAL_IMAGES[page],steps=fmt!="País",
                clues=CLUES[i].split("|") if fmt=="Animal" else None,mystery=fmt=="Imagen misteriosa")
        if fmt=="País":
            countries = ["Francia","Italia","Perú","India","China","Estados Unidos","España","Australia","Brasil","Reino Unido"]
            for (name,page,note),country in zip(PLACES,countries):
                add(page,"¿En qué país está este lugar?",country,countries,name+" · "+country,pic=LOCAL_IMAGES[page])
            for name,clue in [("Japón","Aquí nació el teatro kabuki"),("Argentina","Aquí se baila el tango en Buenos Aires"),
                              ("Italia","Aquí nació la ópera en Florencia"),("España","Aquí se celebra la Tomatina de Buñol")]:
                add(clue,clue+" ¿Qué país es?",name,countries,clue)
    else:
        rows = [r.split("|") for r in (EMOJI if fmt=="Emojis" else EXTRA)]
        for *parts,x in rows:
            if fmt=="Emojis":
                add(x,"¿Qué representan estos emojis?",x,[r[-1] for r in rows],x,emoji=parts[0])
            else:
                add(x,"¿Quién o qué soy?",x,[r[-1] for r in rows],parts[-1],steps=True,clues=parts)
    return pool


ENGLISH = [
    ("I ___ a student.","am","is","are","Con I usamos am"),
    ("She ___ to school every day.","goes","go","going","Tercera persona del singular"),
    ("¿Qué frase es correcta?","He likes tea","He like tea","He liking tea","He necesita likes"),
    ("¿Cómo dices «hasta mañana»?","See you tomorrow","Good morning","See you tonight","Tomorrow significa mañana"),
    ("We ___ ready.","are","am","is","We va con are"),
    ("¿Cómo pides la cuenta?","The bill, please","The menu, please","More water, please","Bill significa cuenta"),
]


def english_rows(used):
    rows = [dict(key="en:"+p,topic="Inglés",prompt=p,answer=a,options=[a,b,c],
                 note=note,level=1,english=True) for p,a,b,c,note in ENGLISH if "en:"+p not in used]
    random.shuffle(rows)
    return rows


def questions(c,used):
    fmt = c["format"]
    n = MODES[c["mode"]][1]
    bank = {"Mixto":temas.SURPRISE,"Inglés":"Inglés"}.get(fmt,c["topic"])
    level = c["level"]
    if fmt in ("Progresivo","Mixto","Inglés","Verdadero o falso"):
        rows = english_rows(used)[:n//2] if fmt=="Inglés" else []
        rows += temas.generate(bank,n-len(rows),level,used,3)
    else:
        rows = special(fmt)
        random.shuffle(rows)
        if fmt=="País":
            rows.sort(key=lambda q:q["prompt"].startswith("¿De qué país"))
            rows = [*rows[:2],*rows[14:],*rows[2:14]]
        rows.sort(key=lambda q:q["key"] in used)
        rows = rows[:n]
    if any(q["key"] in used for q in rows):
        raise ValueError(f"No quedan suficientes preguntas inéditas en {fmt}. Cambia de formato o tema.")
    rows.sort(key=lambda q:(q["level"],len(q["prompt"])))
    if c.get("model"):
        body = dict(model=c["model"],stream=False,format="json",prompt='Elige la pregunta más curiosa para el segundo puesto. Devuelve {"index":0} con el índice desde cero. '+json.dumps([q["prompt"] for q in rows[1:-1]],ensure_ascii=False))
        with urlopen(Request("http://127.0.0.1:11434/api/generate",json.dumps(body).encode(),{"Content-Type":"application/json"}),timeout=30) as r:
            pos = int(json.loads(json.load(r)["response"])["index"])
            if 0<=pos<n-2:
                rows.insert(1,rows.pop(pos+1))
    else:
        pos = max(range(1,n-1),key=lambda j:bool(rows[j].get("pic"))*100-len(rows[j]["prompt"]))
        rows.insert(1,rows.pop(pos))
    positions = [0,1] if fmt=="Verdadero o falso" else [0,1,2]
    random.shuffle(positions)
    for i,q in enumerate(rows):
        if c["mode"]=="Express" and len(q["note"])>43:
            q["note"] = "Solución · "+q["answer"]
        choices = q["options"]
        correct = q["answer"]
        if len(set(x.strip().casefold() for x in choices))!=3 or choices.count(correct)!=1:
            raise ValueError("Opciones inválidas")
        pos = positions[i%len(positions)]
        if fmt=="Verdadero o falso":
            candidate = correct if pos==0 else next(x for x in choices if x!=correct)
            q.update(prompt=q["prompt"]+" → "+candidate,options=["Verdadero","Falso"],answer=["Verdadero","Falso"][pos],note="Solución · "+correct)
        else:
            choices.remove(correct)
            random.shuffle(choices)
            choices.insert(pos,correct)
        if fmt=="Inglés":
            q["english"] = q.get("english") or q["prompt"].startswith("¿Cómo se dice")
        q["rank"] = (["Fácil","Normal","Difícil","Experto","Final"][round(4*i/(n-1))]
                     if level=="auto" else ["Fácil","Medio","Difícil"][q["level"]])
    c["hook"] = {"Animal":"¿Lo adivinas con una pista?","País":"¿Reconoces esta bandera?","Emojis":"Descifra el mensaje",
                 "Imagen misteriosa":"¿Lo ves antes de que se aclare?","Trampa":"Lee con atención"}.get(fmt,
                 random.choice([f"¿Consigues {n} de {n}?","¿Cuántas aciertas sin pausar?"]))
    return rows


def metadata(c,qs):
    topic = qs[0]["topic"] if len({q["topic"] for q in qs})==1 else "Cultura general"
    def headline(q):
        if q.get("pic") and not q.get("clues"):
            return q["note"]
        return q.get("emoji") or (q.get("clues") or [q["prompt"]])[0]
    star = headline(qs[1])
    return {"Títulos":[star,headline(qs[0])+" · "+topic,topic+" · "+headline(qs[-1]),
                       c["hook"]+" · "+topic, f"{len(qs)} retos de {topic} · "+star],
            "Descripción":c["hook"]+" "+ " · ".join(headline(q) for q in qs),
            "Hashtags":"#QuizLab #Shorts #"+ "".join(x for x in topic if x.isalnum()),
            "Categoría":topic,"Nivel":"Progresiva" if c["level"]=="auto" else c["level"],"Destacada":star,
            "Comentario":f"¿Cuántas de {len(qs)} acertaste? ¿Cuál te sorprendió más?"}
