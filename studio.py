"""Estudio local. Los borradores no se sirven desde static."""
import logging
import json
import re
import sqlite3
import tempfile
import threading
import time
import uuid
from contextlib import contextmanager, closing
from flask import Blueprint, request, render_template, send_file, abort, jsonify
from studio_content import ROOT, generate
from studio_render import STYLES, render

studio = Blueprint("studio", __name__, url_prefix="/studio")
CACHE = ROOT/"data"/"studio"
studio_logger = logging.getLogger(__name__)
LOCK = threading.Lock()
TOPICS = dict(mix=("Reto mixto","Mixed quiz"), space=("Planetas","Planets"),
              flags=("Banderas","Flags"), math=("Cálculo","Mental maths"))


def settings(c):
    if not isinstance(c,dict):
        raise ValueError("Configuración inválida")
    for key,allowed in dict(topic=TOPICS,style=STYLES,lang=["es","en"],level=["auto","0","1","2"],
                            font=["serif","sans"],motion=["fade","slide","none"]).items():
        if not isinstance(c.get(key),str) or c[key] not in allowed:
            raise ValueError("Selección incorrecta · "+key)
    for k,a,b in [("count",1,10),("seconds",3,12),("hold",3,9),("options",3,4)]:
        if type(c.get(k))!=int or not a<=c[k]<=b:
            raise ValueError("Valor fuera de rango · "+k)
    for k in ["color","bg"]:
        if not isinstance(c.get(k),str) or not re.fullmatch("(#[0-9a-fA-F]{6})?",c[k]):
            raise ValueError("Color inválido")
    for k in ["music","sound","voice","images"]:
        if type(c.get(k))!=bool:
            raise ValueError("Falta configurar "+k)
    if not c["images"] and c["topic"] in ("flags","mix"):
        raise ValueError("Activa las imágenes para identificar banderas.")
    c["title"] = TOPICS[c["topic"]][c["lang"]=="en"]
    if 4+c["count"]*(c["seconds"]+c["hold"])>180:
        raise ValueError("Reduce la duración a 180 segundos o menos.")
    return c


@contextmanager
def history():
    with closing(sqlite3.connect(CACHE/"history.sqlite")) as db, db:
        db.execute("CREATE TABLE IF NOT EXISTS used (id TEXT PRIMARY KEY, video TEXT)")
        yield db


@studio.get("")
def home():
    return render_template("studio.html", styles=STYLES, topics=TOPICS)


@studio.post("/preview")
def preview():
    if not LOCK.acquire(False):
        return jsonify(error="Hay otro render en curso."),409
    try:
        c = settings(request.get_json())
        CACHE.mkdir(exist_ok=True)
        for old in CACHE.glob("*.mp4"):
            if time.time()-old.stat().st_mtime>86400:
                old.unlink(missing_ok=True)
                old.with_suffix(".json").unlink(missing_ok=True)
        with history() as db:
            used = {row[0] for row in db.execute("SELECT id FROM used")}
        qs = generate(c,used)
        key = uuid.uuid4().hex
        with tempfile.TemporaryDirectory(dir=CACHE) as tmp:
            duration = render(c,qs,ROOT/tmp)
            (ROOT/tmp/"preview.mp4").replace(CACHE/(key+".mp4"))
        en = c["lang"]=="en"
        title = c["title"]+f" · {len(qs)} "+("questions" if en else "preguntas")
        desc = ("Check each solution and count your score." if en else
                "Comprueba cada solución y suma tus aciertos.")
        for q in qs:
            desc += "\n"+q["prompt"]+" "+q["source"]
            if isinstance(q["art"],dict):
                desc += " · "+q["art"]["author"]+" · "+q["art"]["license"]+" "+q["art"]["license_url"]
        report = dict(id=str(uuid.UUID(key)),questions=qs,title=title,description=desc,duration=duration)
        (CACHE/(key+".json")).write_text(json.dumps(report),encoding="utf8")
        return jsonify(report)
    except ValueError as exc:
        return jsonify(error=str(exc)),400
    except Exception:
        studio_logger.exception("Render fallido")
        return jsonify(error="Error de render. Revisa FFmpeg, fuentes y espacio libre."),500
    finally:
        LOCK.release()


@studio.route("/<uuid:key>",methods=["GET","POST"])
def video(key):
    path = CACHE/(key.hex+".mp4")
    if not path.exists():
        abort(404)
    if request.method=="GET":
        return send_file(path,conditional=True)
    data = request.get_json()
    if not isinstance(data,dict) or data.get("approved") is not True or data.get("audience") not in ("kids","general"):
        return jsonify(error="Confirma la revisión y el público."),400
    report = json.loads(path.with_suffix(".json").read_text("utf8"))
    try:
        with history() as db:
            db.execute("BEGIN IMMEDIATE")
            for q in report["questions"]:
                db.execute("INSERT OR IGNORE INTO used VALUES (?,?)",(q["key"],key.hex))
                if db.execute("SELECT video FROM used WHERE id=?",(q["key"],)).fetchone()[0]!=key.hex:
                    raise ValueError("Se exportó otra pieza con estas preguntas. Regenera.")
    except ValueError as exc:
        return jsonify(error=str(exc)),409
    return send_file(path,as_attachment=True,download_name="QuizLab-"+key.hex[:8]+".mp4")
