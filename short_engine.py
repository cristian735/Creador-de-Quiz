"""Cronometraje y montaje del generador 2.0."""
import asyncio
import math
import subprocess
from pathlib import Path
import edge_tts
from PIL import Image, ImageDraw, ImageFont
import showcase as art
from studio_render import FF, probe
from studio_content import ROOT

MODES = {"Express": (22, 4), "Dinámico": (32, 5), "Estándar": (46, 6), "Extendido": (76, 9)}
SKINS = {
    "Azul eléctrico": ("#0645ae", "#55efff", "Órbita"),
    "Galaxia violeta": ("#502094", "#ffb5ff", "Arcade"),
    "Verde esmeralda": ("#046152", "#bfff73", "Bosque"),
    "Naranja energético": ("#942e10", "#ffd471", "Editorial"),
    "Oscuro premium": ("#111832", "#efcf84", "Plano"),
}


def schedule(qs, mode, speech):
    target, count = MODES[mode]
    result = []
    for q,(ask,answer) in zip(qs,speech):
        load = len(q["prompt"]) + sum(map(len,q["options"]))
        reading = 2.3 + load/75 + .16*q["level"] + .12*len(q["options"])
        if q.get("steps"):
            reading = max(3.75,reading)
        if mode=="Express":
            reading = min(3.85,reading)
        result.append([max(reading, ask+.25), max(1.5,answer+.18,len(q["note"])/25)])
    spare = target - sum(map(sum,result))
    for a,b in result:
        yield round((a + max(0,spare)*.73/count)*30), round((b + max(0,spare)*.27/count)*30)


def speech_files(qs,c,folder):
    lengths = []
    for i,q in enumerate(qs):
        pair = []
        for j,line in enumerate((q["prompt"] if i else "",q["answer"])):
            if not line or c["voice"]=="Sin voz":
                pair.append(0)
                continue
            voice = "es-ES-"+c["voice"]+"Neural"
            if j and q.get("english"):
                voice = "en-US-JennyNeural"
            path = folder/f"{i}-{j}.mp3"
            rate = "+14%" if c["tone"]=="Ágil" else "+3%"
            async def save():
                await asyncio.wait_for(edge_tts.Communicate(line,voice,rate=rate).save(str(path)),25)
            try:
                asyncio.run(save())
            except Exception as exc:
                raise ValueError("Voz no disponible. Reintenta o selecciona Sin voz.") from exc
            pair.append(probe(path)[0])
        lengths.append(pair)
    return lengths


def card(c,q,i,n,reveal,step=0):
    base,accent,pattern = SKINS[c["skin"]]
    image = art.background(False,pattern,base).copy()
    draw = ImageDraw.Draw(image,"RGBA")
    for radius in range(600,0,-25):
        draw.ellipse((500-radius,500-radius,500+radius,500+radius),(120,190,255,4))
    draw.rounded_rectangle((63,145,925,1560),64,(3,10,37,145))
    d = ImageDraw.Draw(image)
    def line(s,y,h,size,color="white"):
        art.label(d,s,495,y,790,h,size,color)
    line(f"QUIZLAB    /    {i+1} DE {n}    /    {q['rank'].upper()}",221,60,40,accent)
    art.round_progress(d,i,n,"",accent,reveal)
    line(c["hook"] if not i else "¡Desafío final!" if i==n-1 else "¿Llevas pleno?" if i==1 else q["topic"],392,78,44,accent)
    pic = q.get("pic")
    clues = q.get("clues")
    if pic and (reveal or not clues):
        with Image.open(ROOT/pic["url"].lstrip("/")) as src:
            p = src.convert("RGBA")
            if q.get("mystery") and not reveal:
                p = p.resize((9*2**step,7*2**step)).resize((396,308),Image.Resampling.NEAREST)
            art.photo(image,p,495,707,660,268)
        line(q["prompt"],490,110,55)
    elif clues:
        line(q["prompt"],500,114,60)
        for k,clue in enumerate(clues):
            line(clue if reveal or step>=k else "· · ·",618+98*k,90,46,accent if k==step else "white")
    elif q.get("emoji"):
        line(q["prompt"],520,142,58)
        f = ImageFont.truetype("C:/Windows/Fonts/seguiemj.ttf",135) if Path("C:/Windows/Fonts/seguiemj.ttf").exists() else art.font(135)
        d.text((495,725),q["emoji"],font=f,anchor="mm",fill=accent)
    else:
        line(q["prompt"],656,394,86)
    for k,value in enumerate(q["options"]):
        y = 906+158*k
        good = reveal and value==q["answer"]
        color = art.GREEN if good else "#889bb7" if reveal else "#fafbff"
        art.tile(d,(92,y,898,y+133),color,38,9)
        d.ellipse((118,y+20,211,y+113),art.INK)
        art.label(d,"ABC"[k],164,y+66,73,71,55,accent)
        art.label(d,value,520,y+66,556,105,57,art.INK)
        if good:
            d.line([(812,y+66),(830,y+84),(868,y+42)],art.INK,11)
            for x in (94,891):
                art.star(d,x,y+22,26,art.GOLD)
    if reveal:
        line(q["note"],1432,110,42,art.GREEN)
        if i==n-1:
            line("¿Cuántas acertaste? Comparte tu marca",1520,55,35,accent)
    return image


def frames(c,q,i,n,ask,answer,preview,opening=None):
    accent = SKINS[c["skin"]][1]
    cards = [card(c,q,i,n,False,s) for s in range(3 if q.get("steps") else 1)]
    solved = card(c,q,i,n,True)
    if preview:
        cards = [p.resize((360,640)) for p in cards]
        solved = solved.resize((360,640))
    scale = solved.width/1080
    for t in range(ask+answer):
        reveal = t>=ask
        im = (solved if reveal else cards[t*len(cards)//ask]).copy()
        if i and t<7:
            offset = round(26*scale*(1-t/7)**3)
            im = im.transform(im.size,Image.Transform.AFFINE,(1,0,0,0,1,-offset),
                              fillcolor=SKINS[c["skin"]][0])
        if not reveal:
            left = (ask-t)/30
            ratio = max(0,min(1,2-left))
            from PIL import ImageColor
            hue = tuple(round(a*(1-ratio)+b*ratio) for a,b in zip(ImageColor.getrgb(accent),(255,108,76)))
            clock = art.clock(left,seconds=ask/30,accent=hue,urgent=hue)
            if c["timer"]=="Anillo":
                d = ImageDraw.Draw(im)
                d.arc(tuple(round(v*scale) for v in (429,1386,561,1518)),-90,270-360*t/ask,hue,max(3,int(11*scale)))
                art.label(d,str(math.ceil(left)),495*scale,1450*scale,100*scale,80*scale,int(62*scale),hue)
            else:
                if preview:
                    clock = clock.resize((266,52))
                im.paste(clock,(int(95*scale),int(1370*scale)),clock)
        for k,v in enumerate(q["options"]):
            elapsed = t-ask if reveal else t-k*2
            if reveal and v!=q["answer"] or elapsed>=9 or not i and not reveal:
                continue
            x,y,w,h = [round(a*scale) for a in (82,897+158*k,826,155)]
            if i and t<7:
                y += offset
            bounce = math.sin(math.pi*max(0,elapsed)/9)
            if reveal:
                delta = round(12*scale*bounce)
                im.paste(im.crop((x,y,x+w,y+h)).resize((w+2*delta,h+delta)),(x-delta,y-delta//2))
            else:
                shift = round(32*scale*(1-max(0,elapsed)/9)**3)
                strip = im.crop((x,y,x+w,y+h))
                im.paste(strip.crop((0,0,1,h)).resize((max(1,shift),h)),(x,y))
                im.paste(strip,(x+shift,y))
        if reveal and t-ask<16:
            d = ImageDraw.Draw(im)
            fraction = (t-ask)/16
            row = q["options"].index(q["answer"])
            for j in range(10):
                angle = math.tau*j/10
                x = 495+(351+56*fraction)*math.cos(angle)
                y = 970+158*row+(71+32*fraction)*math.sin(angle)
                art.star(d,x*scale,y*scale,14*(1-fraction)*scale,art.GOLD)
        if opening and i==n-1 and t>=ask+answer-6:
            im = Image.blend(im,opening,(t-(ask+answer-6))/6)
        yield im.tobytes()


def render(c,qs,folder,output,progress,preview=False):
    lengths = speech_files(qs,c,folder)
    times = list(schedule(qs,c["mode"],lengths))
    total = sum(map(sum,times))
    if total > dict(zip(MODES,[25,35,50,90]))[c["mode"]]*30:
        raise ValueError("Las locuciones o los textos son demasiado largos. Elige un modo más largo o Sin voz.")
    parts = []
    opening = Image.frombytes("RGB",(360,640) if preview else (1080,1920),
                              next(frames(c,qs[0],0,len(qs),*times[0],preview)))
    for i,(q,(a,b)) in enumerate(zip(qs,times)):
        size = "360x640" if preview else "1080x1920"
        cmd = [FF,"-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",size,"-r","30","-i","-"]
        tones = ["0"]
        if c["sound"]:
            pitch = 660 if i<len(qs)-1 else 880
            tones += [f".09*sin(2*PI*{pitch}*t)*exp(-14*t)",
                      ".075*sin(5800*t)*exp(-55*mod(t,1))",
                      ".04*sin(3600*t)*exp(-45*mod(t,0.07))*lt(t,0.24)",
                      f".17*(sin(4147*t)+sin(6220*t))*exp(-7*abs(t-{a/30}))*gte(t,{a/30})"]
        if c["music"]:
            ask,answer = lengths[i]
            duck = f"1-0.77*max(lt(t,{ask}),between(t,{a/30},{a/30+answer}))"
            tones.append(f".052*({duck})*sin(2*PI*(220+55*mod(floor(2*t),3))*t)*exp(-5*mod(t,0.5))")
        cmd += ["-f","lavfi","-i","aevalsrc='"+"+".join(tones)+"':s=44100"]
        graph,tracks = "", "[1:a]"
        num = 2
        for j,length in enumerate(lengths[i]):
            if length:
                cmd += ["-i",str(folder/f"{i}-{j}.mp3")]
                graph += f"[{num}:a]adelay={round(j*a*1000/30)}[v{num}];"
                tracks += f"[v{num}]"
                num += 1
        graph += tracks+f"amix=inputs={num-1}:normalize=0,alimiter=limit=0.9[out]"
        part = folder/f"{i}.mp4"
        cmd += ["-filter_complex",graph,"-map","0:v","-map","[out]","-t",str((a+b)/30),
                "-pix_fmt","yuv420p","-c:v","libx264","-preset","ultrafast","-threads","2","-crf","19","-c:a","aac","-ar","44100",str(part)]
        with subprocess.Popen(cmd,stdin=subprocess.PIPE) as p:
            try:
                for t,data in enumerate(frames(c,q,i,len(qs),a,b,preview,opening)):
                    if t%15==0:
                        progress(int(96*(sum(map(sum,times[:i]))+t)/total))
                    p.stdin.write(data)
                p.stdin.close()
                if p.wait(timeout=45):
                    raise ValueError("FFmpeg no pudo codificar la escena")
            finally:
                if p.poll() is None:
                    p.kill()
        parts.append(f"file '{part.name}'")
    (folder/"parts.txt").write_text("\n".join(parts))
    subprocess.run([FF,"-v","error","-y","-f","concat","-i",str(folder/"parts.txt"),"-c","copy","-movflags","+faststart",str(output)],check=True)
    duration,info = probe(output)
    if abs(duration-total/30)>.25 or "Audio: aac" not in info or "Video: h264" not in info:
        raise ValueError("Error de sincronización del MP4")
    return duration
