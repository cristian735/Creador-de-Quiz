"""Cola local de un solo consumidor y observaciones manuales por ventana."""
import csv
import io
import json
import math
import os
import secrets
from flask import g, has_request_context
import sqlite3
import tempfile
import threading
import uuid
import zipfile
from contextlib import contextmanager, closing
from datetime import datetime, timezone
from pathlib import Path
from flask import Blueprint, request, jsonify, render_template, send_file, abort
from short_engine import ROOT, MODES, SKINS, render
from short_content import FORMATS, questions, metadata
import temas

lab = Blueprint("lab",__name__,url_prefix="/lab")
HOSTED = bool(os.environ.get("RENDER") or os.environ.get("RENDER_SERVICE_ID"))


def owner():
    if not HOSTED:
        return "local"
    if not has_request_context():
        raise RuntimeError("Falta el navegador de origen")
    if not hasattr(g, "library"):
        token = request.cookies.get("__Host-quizlab", "")
        if len(token)!=64 or any(ch not in "0123456789abcdef" for ch in token):
            token = secrets.token_hex(32)
            g.new_library = True
        g.library = token
    return g.library


@lab.after_app_request
def library_cookie(response):
    if HOSTED and (request.path in ("/","/lab","/api/generate") or request.path.startswith("/lab/")):
        token = owner()
        if getattr(g,"new_library",False):
            response.set_cookie("__Host-quizlab",token,secure=True,httponly=True,samesite="Lax",max_age=31536000)
        response.headers["Cache-Control"] = "private, no-store"
    return response
DIR = ROOT/"data"/"lab"
LOCK = threading.Lock()
WORKER = threading.Lock()
FIELDS = ["vistas","interesadas","porcentaje_medio","media_s","sigue","desliza","likes","comentarios","suscriptores","r5","r10","r20","r30"]
SELECT = dict(mode=["Dinámico","Express","Estándar","Extendido"],format=FORMATS,topic=temas.TOPICS,
              skin=list(SKINS),level=["auto",*temas.LEVELS],timer=["Barra","Anillo"],
              voice=["Sin voz","Elvira","Alvaro"],tone=["Ágil","Natural"])


@contextmanager
def db():
    DIR.mkdir(exist_ok=True)
    with closing(sqlite3.connect(DIR/"lab.sqlite",timeout=20)) as con,con:
        con.row_factory = sqlite3.Row
        con.execute("""CREATE TABLE IF NOT EXISTS jobs (
            id TEXT PRIMARY KEY, batch TEXT, day INTEGER, created TEXT, config TEXT, questions TEXT,
            meta TEXT, status TEXT, progress INTEGER DEFAULT 0, duration REAL, error TEXT, approved INTEGER DEFAULT 0,
            owner TEXT DEFAULT 'local')""")
        if not any(r[1]=="owner" for r in con.execute("PRAGMA table_info(jobs)")):
            con.execute("ALTER TABLE jobs ADD COLUMN owner TEXT DEFAULT 'local'")
        con.execute("CREATE TABLE IF NOT EXISTS metrics (id TEXT, hours INTEGER, payload TEXT, PRIMARY KEY(id,hours))")
        yield con


def insert(con,batch,day,c,qs,meta,status="cola",duration=None,key=None,library=None):
    con.execute("INSERT INTO jobs(id,batch,day,created,config,questions,meta,status,duration,owner) VALUES(?,?,?,?,?,?,?,?,?,?)",
                (key or uuid.uuid4().hex,batch,day,datetime.now(timezone.utc).isoformat(timespec="seconds"),
                 json.dumps(c),json.dumps(qs),json.dumps(meta),status,duration,library or owner()))


def control(key,settings,rows,duration,library=None):
    settings.update(version="Control",timer="Barra",hook="Inicio directo")
    with db() as con:
        insert(con,key,1,settings,rows,metadata(settings,rows),"listo",duration,key,library)


def worker():
    while True:
        with LOCK,db() as con:
            row = con.execute("SELECT * FROM jobs WHERE status='cola' ORDER BY rowid LIMIT 1").fetchone()
            if not row:
                WORKER.release()
                return
            key = row["id"]
            con.execute("UPDATE jobs SET status='render',error=NULL WHERE id=?",(key,))
        def tick(value):
            with db() as con:
                if not con.execute("UPDATE jobs SET progress=? WHERE id=? AND status='render'",(value,key)).rowcount:
                    raise InterruptedError()
        try:
            config = json.loads(row["config"])
            with tempfile.TemporaryDirectory(dir=DIR) as tmp:
                duration = render(config,json.loads(row["questions"]),Path(tmp),DIR/(key+".mp4"),tick,config["preview"])
            with db() as con:
                con.execute("UPDATE jobs SET status='listo',progress=100,duration=? WHERE id=? AND status='render'",(duration,key))
        except InterruptedError:
            continue
        except Exception as exc:
            with db() as con:
                con.execute("UPDATE jobs SET status='error',error=? WHERE id=? AND status='render'",(str(exc)[:300],key))


def start():
    with LOCK:
        if WORKER.acquire(False):
            with db() as con:
                con.execute("UPDATE jobs SET status='cola' WHERE status='render'")
            threading.Thread(target=worker,daemon=True).start()


@lab.errorhandler(ValueError)
def bad(exc):
    return jsonify(error=str(exc)),400


@lab.get("")
def home():
    start()
    return render_template("lab.html",select=SELECT,fields=FIELDS)


@lab.post("/create")
def create():
    form = request.form
    c = {k:form.get(k) for k in SELECT}
    if any(v not in SELECT[k] for k,v in c.items()):
        raise ValueError("Configuración incorrecta")
    week = "week" in form
    c.update(version="2.0",model=form.get("model","").strip()[:100],music="music" in form,
             sound="sound" in form,preview="preview" in form and not week)
    batch = uuid.uuid4().hex
    topics = form.getlist("categories") or [c["topic"]]
    if any(x not in temas.TOPICS for x in topics):
        raise ValueError("Tema incorrecto")
    with db() as con:
        con.execute("BEGIN IMMEDIATE")
        used = {q["key"] for r in con.execute("SELECT questions FROM jobs WHERE owner=? AND status NOT IN ('cancelado','error') ORDER BY rowid DESC LIMIT 10",(owner(),))
                for q in json.loads(r[0]) if "key" in q}
        for i in range(21 if week else 1):
            item = dict(c,topic=topics[i%len(topics)])
            if week:
                item["format"] = ["Progresivo","Verdadero o falso"][i//len(topics)%2]
                if not form.getlist("categories") and c["topic"]==temas.SURPRISE:
                    item["format"] = ["Progresivo","Animal","País","Mixto","Imagen misteriosa","Trampa","Emojis","Tres pistas","Inglés","Verdadero o falso"][i] if i<10 else ["Mixto","Progresivo","Verdadero o falso"][i%3]
                item["skin"] = list(SKINS)[i%5]
            try:
                qs = questions(item,used)
            except ValueError:
                if not week or item["topic"]!=temas.SURPRISE:
                    raise
                item["format"] = "Mixto"
                qs = questions(item,used)
            used.update(q["key"] for q in qs)
            insert(con,batch,i//3+1,item,qs,metadata(item,qs))
    start()
    return jsonify(batch=batch)


@lab.get("/jobs")
def jobs():
    with db() as con:
        metrics = {(r[0],r[1]):json.loads(r[2]) for r in con.execute("SELECT metrics.* FROM metrics JOIN jobs USING(id) WHERE owner=?",(owner(),))}
        out = []
        for r in con.execute("SELECT * FROM jobs WHERE owner=? ORDER BY rowid DESC",(owner(),)):
            x = dict(r)
            x.pop("owner")
            qs = json.loads(x.pop("questions"))
            x["count"] = len(qs)
            x["review"] = [dict(prompt=q["prompt"],answer=q.get("answer",""),source=q.get("source") or q.get("pic",{}).get("source","")) for q in qs]
            for k in ("config","meta"):
                x[k] = json.loads(x[k])
            x["results"] = {h:metrics.get((x["id"],h),{}) for h in (24,48)}
            out.append(x)
        return jsonify(out)


@lab.post("/action/<key>/<action>")
def action(key,action):
    with db() as con:
        if action in ("cancel","resume"):
            target = "cancelado" if action=="cancel" else "cola"
            valid = ("render","cola") if action=="cancel" else ("cancelado","error")
            con.execute("UPDATE jobs SET status=?,progress=0 WHERE owner=? AND (batch=? OR id=?) AND status IN (?,?)",(target,owner(),key,key,*valid))
        elif action=="approve":
            con.execute("UPDATE jobs SET approved=1 WHERE id=? AND owner=? AND status='listo'",(key,owner()))
        elif action in ("export","experiment"):
            r = con.execute("SELECT * FROM jobs WHERE id=? AND owner=? AND status='listo'",(key,owner())).fetchone()
            if not r:
                abort(404)
            c = json.loads(r["config"])
            if c["version"]!="2.0":
                abort(400)
            if action=="experiment":
                field,value = request.form["variable"],request.form["value"]
                if field not in ("skin","timer","voice","tone") or value not in SELECT[field] or c[field]==value:
                    raise ValueError("Elige un valor diferente")
                c[field] = value
                c["reference"] = key
            else:
                c["preview"] = False
            insert(con,uuid.uuid4().hex,1,c,json.loads(r["questions"]),json.loads(r["meta"]))
        else:
            abort(404)
    start()
    return jsonify(ok=True)


def path(r):
    return (ROOT/"static"/"videos" if json.loads(r["config"])["version"]=="Control" else DIR)/(r["id"]+".mp4")


@lab.get("/video/<key>")
def video(key):
    with db() as con:
        r = con.execute("SELECT * FROM jobs WHERE id=? AND owner=? AND status='listo'",(key,owner())).fetchone()
        if not r or ("download" in request.args and not r["approved"]):
            abort(403)
        return send_file(path(r),conditional=True,as_attachment="download" in request.args)


@lab.get("/zip/<batch>")
def archive(batch):
    with db() as con:
        rows = con.execute("SELECT * FROM jobs WHERE batch=? AND owner=? ORDER BY rowid",(batch,owner())).fetchall()
    if not rows or any(not r["approved"] for r in rows):
        return "Revisa y aprueba todos los vídeos antes de descargar.",409
    csvfile = io.StringIO()
    writer = csv.writer(csvfile)
    writer.writerow(["id","día","títulos","descripción","hashtags"])
    result = DIR/(rows[0]["id"]+".zip")
    with zipfile.ZipFile(result,"w") as z:
        for r in rows:
            m = json.loads(r["meta"])
            writer.writerow([r["id"],r["day"]," | ".join(m["Títulos"]),m["Descripción"],m["Hashtags"]])
            z.write(path(r),f"Dia-{r['day']}/{r['id']}.mp4")
        z.writestr("metadata.csv",csvfile.getvalue().encode("utf-8-sig"))
    return send_file(result,as_attachment=True)


@lab.post("/metrics")
def metrics():
    file = request.files.get("csv")
    rows = csv.DictReader(io.StringIO(file.read().decode("utf-8-sig"))) if file else [request.form]
    count = 0
    with db() as con:
        for r in rows:
            key,h = r.get("id"),r.get("hours")
            if h not in ("24","48") or not con.execute("SELECT 1 FROM jobs WHERE id=? AND owner=?",(key,owner())).fetchone():
                raise ValueError("Revisa id y hours (24 o 48)")
            values = {k:float(r[k]) for k in FIELDS if r.get(k)}
            if not values or any(not math.isfinite(v) or v<0 or (k in ("sigue","desliza") and v>100) for k,v in values.items()):
                raise ValueError("Métricas no válidas")
            con.execute("INSERT OR REPLACE INTO metrics VALUES(?,?,?)",(key,h,json.dumps(values)))
            count += 1
        if not count:
            raise ValueError("CSV vacío")
    return jsonify(ok=True)
