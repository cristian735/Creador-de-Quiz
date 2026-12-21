import asyncio
import math
import subprocess
import re
from pathlib import Path
import edge_tts
import imageio_ffmpeg
from PIL import Image, ImageColor
from showcase import STYLES, card, intro
from studio_content import ROOT

FF = imageio_ffmpeg.get_ffmpeg_exe()


def frame(c, qs, i, reveal=False):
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
        return intro(c["title"], f"Can you get {n}/{n}?" if en else f"¿Lograrás {n}/{n}?",
                     f"{c['seconds']} s × {n}", **theme)
    if i==n:
        return intro(c["title"], "Your score?" if en else "¿Tu puntuación?",
                     "Which one surprised you?" if en else "¿Cuál te sorprendió?", **theme)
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
    return card(c["title"],q["prompt"],options,correct,i,n,reveal,pic,
                note=q["note"],seconds=c["seconds"],level=levels[q["level"]],**theme)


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
    scenes = [(-1,False,1.5)]
    for i in range(len(qs)):
        scenes.extend([(i,False,c["seconds"]),(i,True,c["hold"])])
    scenes.append((len(qs),False,2.5))
    files = []
    for num,(i,reveal,seconds) in enumerate(scenes):
        frame(c,qs,i,reveal).save(folder/"card.bmp")
        question = 0<=i<len(qs)
        timer = question and not reveal
        cmd = [FF,"-loglevel","error","-y","-loop","1","-framerate","30","-i","card.bmp"]
        tones = ["0"]
        if c["music"]:
            tones.append("0.035*sin(2*PI*(220+55*mod(floor(2*t),3))*t)*exp(-6*mod(t,0.5))")
        if question and c["sound"]:
            tones.append("0.14*sin(2*PI*950*t)*exp(-65*mod(t,1))" if timer else
                         "0.12*(sin(4147*t)+sin(6220*t))*exp(-5*t)")
        cmd += ["-f","lavfi","-i","aevalsrc='"+"+".join(tones)+"':s=44100"]
        audio = "[1:a]anull"
        if question and c["voice"]:
            q = qs[i]
            script = q["answer"]+". "+q["note"] if reveal else q["prompt"].replace("×"," times " if c["lang"]=="en" else " por ").replace("= ?","")
            try:
                asyncio.run(speak(script,folder/"voice.mp3",c["lang"]=="en"))
            except Exception as exc:
                raise ValueError("Falló la voz en línea. Reintenta o desactívala.") from exc
            if probe(folder/"voice.mp3")[0]>seconds-.1:
                raise ValueError("La voz supera la escena. Amplía los tiempos o desactiva la voz.")
            cmd += ["-i","voice.mp3"]
            audio = "[1:a][2:a]amix=inputs=2:normalize=0,alimiter=limit=0.95"
        video = "[0:v]null"
        if timer:
            color = (c["color"] or STYLES[c["style"]][1]).replace("#","0x")
            video = (f"color={color}:s=780x26:r=30[bar];[0:v]crop=780:26:120:1450[track];"
                     f"[track][bar]overlay=x='-780*t/{seconds}':y=0[progress];"
                     "[0:v][progress]overlay=120:1450")
        if c["motion"]!="none" and reveal:
            video += (",zoompan=z='1+0.045*max(0,1-on/9)':x='iw/2-iw/zoom/2':"
                      "y='ih/2-ih/zoom/2':d=1:s=1080x1920:fps=30,setsar=1")
        if c["motion"]=="fade":
            video += ",fade=in:d=0.16"
        if c["motion"]=="slide":
            video += ",pad=1160:1920:80:0,crop=1080:1920:x='80*min(1,t*5)':y=0"
        filename = f"s{num}.mp4"
        cmd += ["-filter_complex",video+"[v];"+audio+"[a]","-map","[v]","-map","[a]",
                "-t",str(seconds),"-pix_fmt","yuv420p","-c:v","libx264","-preset","veryfast",
                "-threads","2","-crf","17","-c:a","aac",filename]
        subprocess.run(cmd,cwd=folder,check=True,timeout=140)
        files.append(f"file '{filename}'")
    (folder/"list.txt").write_text("\n".join(files))
    subprocess.run([FF,"-loglevel","error","-f","concat","-safe","0","-i","list.txt",
                    "-c","copy","-movflags","+faststart","preview.mp4"],cwd=folder,check=True,timeout=45)
    duration,info = probe(folder/"preview.mp4")
    if abs(duration-sum(s[2] for s in scenes))>.4 or not all(
            tag in info for tag in ("1080x1920","30 fps","Video: h264","Audio: aac")):
        raise ValueError("El MP4 no supera el control de formato o duración.")
    return duration
