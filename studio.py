"""Estudio local. Los borradores no se sirven desde static."""
import errno
import json
import logging
import re
import shutil
import sqlite3
import tempfile
import threading
import time
import uuid
from contextlib import contextmanager, closing
from pathlib import Path
from flask import Blueprint, request, render_template, send_file, abort, jsonify
import temas
from studio_content import ROOT, generate
from studio_render import HOOK_SECONDS, OUTRO_SECONDS, STYLES, RenderError, render, timeline

studio = Blueprint("studio", __name__, url_prefix="/studio")
CACHE = ROOT/"data"/"studio"
studio_logger = logging.getLogger(__name__)
LOCK = threading.Lock()
TOPICS = dict(mix=("Reto mixto","Mixed quiz"), space=("Planetas","Planets"),
              flags=("Banderas","Flags"), math=("Cálculo","Mental maths"))


def settings(c):
    if not isinstance(c,dict):
        raise ValueError("Configuración inválida")
    for key,allowed in dict(topic=(*TOPICS, *temas.TOPICS),style=STYLES,lang=["es","en"],level=["auto","0","1","2"],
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
    if c["topic"] in temas.TOPICS:
        if c["lang"] != "es":
            raise ValueError("Este banco está disponible en español.")
        c["title"] = c["topic"]
    else:
        c["title"] = TOPICS[c["topic"]][c["lang"]=="en"]
    if sum(seconds for _, _, seconds in timeline(c)) > 180:
        raise ValueError("Reduce la duración a 180 segundos o menos.")
    return c


@contextmanager
def history():
    with closing(sqlite3.connect(CACHE/"history.sqlite")) as db, db:
        db.execute("CREATE TABLE IF NOT EXISTS used (id TEXT PRIMARY KEY, video TEXT)")
        yield db


@studio.get("")
def home():
    return render_template("studio.html", styles=STYLES, topics=TOPICS, topic_groups=temas.GROUPS,
                           hook_seconds=HOOK_SECONDS, outro_seconds=OUTRO_SECONDS)


def cleanup_drafts():
    cutoff = time.time() - 86400
    for old in CACHE.glob("*.mp4"):
        try:
            if old.stat().st_mtime < cutoff:
                old.unlink(missing_ok=True)
                old.with_suffix(".json").unlink(missing_ok=True)
        except OSError as exc:
            # Windows no permite borrar un vídeo abierto en otra pestaña.
            studio_logger.warning("Limpieza aplazada de %s (%s)", old.name, exc)


@studio.post("/preview")
def preview():
    if not LOCK.acquire(False):
        return jsonify(error="Hay otro render en curso."),409
    try:
        c = settings(request.get_json())
        CACHE.mkdir(exist_ok=True)
        cleanup_drafts()
        with history() as db:
            used = {row[0] for row in db.execute("SELECT id FROM used")}
        qs = generate(c,used)
        key = uuid.uuid4().hex
        with tempfile.TemporaryDirectory(dir=CACHE) as tmp:
            duration = render(c,qs,Path(tmp))
            # Un traslado dentro de la misma unidad conserva los permisos privados
            # del directorio temporal de Windows. La copia hereda los del estudio.
            shutil.copyfile(Path(tmp)/"preview.mp4", CACHE/(key+".mp4"))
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
    except RenderError as exc:
        studio_logger.exception("Fallo de FFmpeg")
        return jsonify(error=str(exc)),500
    except sqlite3.Error:
        studio_logger.exception("Historial del estudio inaccesible")
        return jsonify(error="No se pudo leer el historial del estudio. Comprueba el acceso a data/studio/history.sqlite."),500
    except OSError as exc:
        studio_logger.exception("Error de archivo en el estudio")
        if exc.errno == errno.ENOSPC:
            return jsonify(error="No hay espacio para el vídeo. Libera espacio en la unidad del proyecto."),500
        if isinstance(exc, PermissionError):
            return jsonify(error="No se pudo guardar la vista previa. Cierra los archivos abiertos de data/studio y revisa sus permisos."),500
        return jsonify(error=f"No se pudo abrir o guardar un archivo del estudio ({exc.strerror or type(exc).__name__})."),500
    except Exception as exc:
        studio_logger.exception("Render fallido")
        return jsonify(error=f"No se pudo generar la vista previa ({type(exc).__name__}). Consulta el registro de QuizLab."),500
    finally:
        LOCK.release()


@studio.route("/<uuid:key>",methods=["GET","POST"])
def video(key):
    path = CACHE/(key.hex+".mp4")
    if not path.exists():
        abort(404)
    if request.method=="GET":
        try:
            return send_file(path,conditional=True)
        except PermissionError:
            return jsonify(error="La vista previa se guardó con otra cuenta. Vuelve a generarla."),403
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
