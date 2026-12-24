import asyncio
import logging
import re
import subprocess
import edge_tts
import imageio_ffmpeg
from PIL import Image, ImageColor
from showcase import HOOK_SECONDS, REVEAL_MOTION, STYLES, card, final_hook, intro, save_clock_frames
from studio_content import ROOT

FF = imageio_ffmpeg.get_ffmpeg_exe()
OUTRO_SECONDS = 2


class RenderError(RuntimeError):
    pass


def run_ffmpeg(args, folder, scene, timeout):
    try:
        subprocess.run([FF,"-nostdin","-loglevel","error","-y",*args],
                       cwd=folder,capture_output=True,encoding="utf8",errors="replace",
                       timeout=timeout,check=True)
    except FileNotFoundError as exc:
        raise RenderError("No se encontró el ejecutable de FFmpeg. Reinstala imageio-ffmpeg.") from exc
    except subprocess.TimeoutExpired as exc:
        raise RenderError(f"FFmpeg superó los {timeout} s al procesar {scene}. Prueba una escena más corta.") from exc
    except subprocess.CalledProcessError as exc:
        logging.getLogger(__name__).error("FFmpeg en %s\n%s", scene, exc.stderr)
        detail = (exc.stderr or "").lower()
        if "no space left" in detail:
            raise RenderError("FFmpeg se quedó sin espacio. Libera espacio en la unidad del proyecto.") from exc
        if "unknown encoder" in detail:
            raise RenderError("Este FFmpeg necesita los codificadores libx264 y AAC. Reinstala imageio-ffmpeg.") from exc
        raise RenderError(f"FFmpeg falló al procesar {scene} (código {exc.returncode}). "
                          "Consulta el registro de QuizLab.") from exc


def timeline(c):
    """-1 identifica el gancho y count identifica la tarjeta de cierre."""
    for i in range(c["count"]):
        if i and i == c["count"] - 1:
            yield -1, False, HOOK_SECONDS
        yield i, False, c["seconds"]
        yield i, True, c["hold"]
    yield c["count"], False, OUTRO_SECONDS


def frame(c, qs, i, reveal=False, remaining=HOOK_SECONDS):
    en = c["lang"] == "en"
    theme = dict(style=c["style"], bg=c["bg"], accent=c["color"], serif=c["font"]=="serif")
    for value, dark in [(c["bg"],True),(c["color"],False)]:
        if value:
            r,g,b = ImageColor.getrgb(value)
            light = .2126*r+.7152*g+.0722*b
            if (dark and light>115) or (not dark and light<155):
                raise ValueError("Elige un fondo oscuro y un acento claro.")
    n = len(qs)
    if i<0:
        return final_hook(c["title"], n, remaining, en, **theme)
    if i==n:
        if n == 1:
            return intro(c["title"], "Did you get it?" if en else "¿La acertaste?",
                         "Quiz complete" if en else "Reto completado", **theme)
        return intro(c["title"], "Your score?" if en else "¿Cuántas acertaste?",
                     f"Out of {n}" if en else f"De {n} posibles", **theme)
    q = qs[i]
    pic = q["art"] if c["images"] else None
    if isinstance(pic,dict):
        with Image.open(ROOT/pic["url"].lstrip("/")) as src:
            if min(src.size)<260:
                raise ValueError("Resolución insuficiente.")
            pic = src.copy()
    options = dict(zip("ABCD",q["options"]))
    correct = next(k for k,v in options.items() if v==q["answer"])
    levels = ("Easy","Medium","Hard") if en else ("Fácil","Medio","Difícil")
    return card(q.get("topic",c["title"]),q["prompt"],options,correct,i,n,reveal,pic,
                note=q["note"],seconds=None,level=levels[q["level"]],**theme)


def probe(path):
    info = subprocess.run([FF,"-i",str(path)],capture_output=True,encoding="utf8",errors="replace").stderr
    match = re.search(r"Duration: (\d+):(\d+):([\d.]+)",info)
    if not match:
        raise ValueError("No se pudo verificar la duración.")
    return int(match[1])*3600+int(match[2])*60+float(match[3]),info


async def speak(script,path,en):
    voice = "en-US-JennyNeural" if en else "es-ES-ElviraNeural"
    await asyncio.wait_for(edge_tts.Communicate(script,voice).save(str(path)),25)


def render(c,qs,folder):
    scenes = list(timeline(c))
    clock = save_clock_frames(folder,c["seconds"],c["color"] or STYLES[c["style"]][1])
    files = []
    for num,(i,reveal,seconds) in enumerate(scenes):
        question = 0<=i<len(qs)
        timer = question and not reveal
        if i == -1:
            for step in range(HOOK_SECONDS):
                frame(c,qs,i,remaining=HOOK_SECONDS-step).save(folder/f"hook_{step}.png")
            cmd = ["-framerate","1","-i","hook_%d.png"]
            scene = "el gancho final"
        else:
            frame(c,qs,i,reveal).save(folder/"card.bmp")
            cmd = ["-loop","1","-framerate","30","-i","card.bmp"]
            scene = "el cierre"
            if question:
                scene = ("la respuesta " if reveal else "la pregunta ") + str(i+1)
        tones = ["0"]
        if c["music"]:
            tones.append("0.035*sin(2*PI*(220+55*mod(floor(2*t),3))*t)*exp(-6*mod(t,0.5))")
        if question and c["sound"]:
            tones.append("0.14*sin(2*PI*950*t)*exp(-65*mod(t,1))" if timer else
                         "0.12*(sin(4147*t)+sin(6220*t))*exp(-5*t)")
        if i == -1 and c["sound"]:
            tones.append("0.15*sin(2*PI*(440+110*floor(t))*t)*exp(-9*mod(t,1))")
        cmd += ["-f","lavfi","-i","aevalsrc='"+"+".join(tones)+"':s=44100"]
        video = "[0:v]fps=30"
        if timer:
            cmd += ["-framerate","30","-i",clock.name]
            video = "[0:v][2:v]overlay=100:1420:shortest=1"
        audio = "[1:a]anull"
        if question and c["voice"] and (i != 0 or reveal):
            q = qs[i]
            script = q["answer"]+". "+q["note"] if reveal else q["prompt"].replace("×"," times " if c["lang"]=="en" else " por ").replace("= ?","")
            try:
                asyncio.run(speak(script,folder/"voice.mp3",c["lang"]=="en"))
            except Exception as exc:
                raise ValueError(f"Falló la voz en línea en {scene}. Reintenta o desactívala.") from exc
            spoken = probe(folder/"voice.mp3")[0]
            tempo = max(1,spoken/(seconds-.1))
            if tempo > 1.3:
                raise ValueError(f"La voz de {scene} dura {spoken:.1f} s. Amplía el tiempo o desactiva la voz.")
            cmd += ["-i","voice.mp3"]
            audio = (f"[{3 if timer else 2}:a]atempo={tempo:.4f}[voice];"
                     "[1:a][voice]amix=inputs=2:normalize=0,alimiter=limit=0.95")
        if c["motion"]!="none" and reveal:
            video += "," + REVEAL_MOTION
        if num and c["motion"]=="fade":
            video += ",fade=in:d=0.16"
        if num and c["motion"]=="slide":
            video += ",pad=1160:1920:80:0,crop=1080:1920:x='80*min(1,t*5)':y=0"
        filename = f"s{num}.mp4"
        cmd += ["-filter_complex",video+"[v];"+audio+"[a]","-map","[v]","-map","[a]",
                "-t",str(seconds),"-pix_fmt","yuv420p","-c:v","libx264","-preset","veryfast",
                "-threads","2","-crf","17","-c:a","aac","-ar","44100","-ac","1",filename]
        run_ffmpeg(cmd,folder,scene,140)
        files.append(f"file '{filename}'")
    (folder/"list.txt").write_text("\n".join(files))
    run_ffmpeg(["-f","concat","-safe","0","-i","list.txt",
                "-c","copy","-movflags","+faststart","preview.mp4"],folder,"el montaje final",45)
    duration,info = probe(folder/"preview.mp4")
    if abs(duration-sum(s[2] for s in scenes))>.4 or not all(
            tag in info for tag in ("1080x1920","30 fps","Video: h264","Audio: aac")):
        raise ValueError("El MP4 no supera el control de formato o duración.")
    return duration
