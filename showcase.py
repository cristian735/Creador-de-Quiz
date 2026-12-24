"""Composición de QuizLab para pantallas verticales y horizontales."""
from functools import lru_cache
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageOps, ImageFont

INK = "#10183f"
GOLD = "#ffdf42"
GREEN = "#47f997"
HOOK_SECONDS = 3
REVEAL_MOTION = ("zoompan=z='1+0.045*max(0,1-on/9)':x='iw/2-iw/zoom/2':"
                 "y='ih/2-ih/zoom/2':d=1:s=1080x1920:fps=30,setsar=1")
COLORS = ("#ff668d", "#53e6ff", "#ffcb41", "#bd9bff")
STYLES = {
    "Órbita": ("#1947c7", GOLD, 52),
    "Arcade": ("#5920ae", "#6effde", 17),
    "Bosque": ("#006359", "#cbff61", 78),
    "Editorial": ("#9b253e", "#ffe29b", 9),
    "Plano": ("#13446f", "#ffbc84", 32),
}


@lru_cache(maxsize=96)
def font(size, serif=False):
    for file in ("C:/Windows/Fonts/" + ("georgiab.ttf" if serif else "seguibl.ttf"),
                 "/usr/share/fonts/truetype/dejavu/DejaVu" + ("Serif" if serif else "Sans") + "-Bold.ttf",
                 "/System/Library/Fonts/Supplemental/Arial Bold.ttf"):
        if Path(file).is_file():
            return ImageFont.truetype(file, size)
    return ImageFont.load_default(size)


def label(d, s, x, y, w, h, size, color="white", outline=0, serif=False):
    s = str(s)
    for sz in range(size, 16, -2):
        f = font(sz, serif)
        lines = [""]
        for word in s.split():
            test = (lines[-1]+" "+word).strip()
            if lines[-1] and d.textlength(test, font=f) > w-2*outline:
                lines.append(word)
            else:
                lines[-1] = test
        gap = max(6, sz//7)
        boxes = [d.textbbox((0,0), line, font=f) for line in lines]
        height = sum(b[3]-b[1] for b in boxes)+gap*(len(lines)-1)
        if height+2*outline <= h and all(b[2]-b[0]+2*outline <= w for b in boxes):
            top = y-height/2
            for line, b in zip(lines, boxes):
                pos = (x-(b[2]+b[0])/2, top-b[1])
                if outline:
                    d.text((pos[0], pos[1]+outline), line, font=f, fill=INK,
                           stroke_width=outline, stroke_fill=INK)
                d.text(pos, line, font=f, fill=color, stroke_width=outline, stroke_fill=INK)
                top += b[3]-b[1]+gap
            return
    raise ValueError("El texto no cabe en la escena. Reduce su longitud.")


def star(d, x, y, r, color, points=4):
    vertices = []
    for k in range(points*2):
        a = math.pi*k/points
        length = r if not k%2 else r*.39
        vertices.append((x+math.sin(a)*length, y-math.cos(a)*length))
    d.polygon(vertices, color)


@lru_cache(maxsize=5)
def background(wide, style, bg):
    w,h = (1920,1080) if wide else (1080,1920)
    im = Image.new("RGB",(w,h),bg)
    custom = Path(__file__).parent / "static" / "quiz_background.png"
    if not wide and custom.is_file() and style=="Órbita":
        with Image.open(custom) as src:
            im = Image.blend(im, ImageOps.fit(src.convert("RGB"),(w,h)), .45)
    d = ImageDraw.Draw(im,"RGBA")
    for y in range(h):
        d.line((0,y,w,y),(0,5,55,int(145*y/h)))
    cx,cy = w*.47,h*.43
    if style=="Órbita":
        for j in range(22):
            a = j*math.pi/11
            d.polygon([(cx,cy)]+[(cx+2300*math.cos(t),cy+2300*math.sin(t))
                                 for t in (a,a+.135)],(90,214,255,36))
    elif style=="Bosque":
        for r in range(150,2100,140):
            d.ellipse((cx-r,cy-r,cx+r,cy+r),outline=(175,255,134,30),width=56)
    elif style=="Editorial":
        for j in range(-h,w,145):
            d.line((j,0,j+h,h),(255,194,139,32),48)
    else:
        step = 84 if style=="Plano" else 144
        for j in range(0,max(w,h),step):
            d.line((0,j,w,j),(255,255,255,27),3)
            d.line((j,0,j,h),(255,255,255,27),3)
            if style=="Arcade":
                d.rectangle((j,j,j+step,j+step),(214,122,255,50))
    for x in range(0,w,32):
        for y in range(0,h,32):
            r = int(10- min(x+y,w-x+h-y)/82)
            if r>0:
                d.ellipse((x-r,y-r,x+r,y+r),(255,255,255,55))
    for x,y,r in [(65,160,29),(w-100,335,35),(w-65,h-280,24),(55,h-180,38)]:
        star(d,x,y,r,GOLD)
        star(d,x+35,y-42,12,"white")
    return im


def tile(d, rect, color, radius=36, depth=10):
    x,y,a,b = rect
    d.rounded_rectangle((x,y,a,b+depth),radius,INK)
    d.rounded_rectangle(rect,radius,color,INK,6)


def photo(im, pic, x, y, w, h):
    p = ImageOps.contain(pic,(w,h),Image.Resampling.LANCZOS).convert("RGBA")
    x,y = int(x-p.width/2),int(y-p.height/2)
    tile(ImageDraw.Draw(im),(x-12,y-12,x+p.width+12,y+p.height+12),"white",16,6)
    im.paste(p,(x,y),p)


def intro(title, text, foot, wide=False, style="Órbita", bg=None, accent=None,
          progress=1, serif=False, symbol="?"):
    base,tint,_ = STYLES[style]
    accent = accent or tint
    im = background(wide,style,bg or base).copy()
    d = ImageDraw.Draw(im)
    x,y = (480,505) if wide else (505,495)
    r = int(161+22*math.sin(progress*math.pi))
    d.ellipse((x-r,y-r,x+r,y+r),accent,INK,10)
    d.arc((x-r+22,y-r+22,x+r-22,y+r-22),198,284,"white",13)
    label(d,symbol,x,y,260,280,275,INK)
    for side in (-1,1):
        star(d,x+side*239,y+side*79,49,"white")
        star(d,x+side*286,y-side*69,32,accent)
    x,y = (1280,495) if wide else (505,1050)
    tile(d,(x-363,y-292,x+363,y-174),accent,56)
    label(d,title.upper(),x,y-233,650,80,54,INK)
    label(d,text,x,y+34,850,318,117,"white",8,serif)
    label(d,foot,x,y+315,790,115,55,accent,5)
    d.rounded_rectangle((x-322,y+425,x+322,y+451),13,INK)
    d.rounded_rectangle((x-317,y+430,x-317+634*max(.01,min(progress,1)),y+446),8,accent)
    return im


def final_hook(title, count, remaining, en=False, **theme):
    return intro(title, "Last question!" if en else "¡Última pregunta!",
                 f"Can you get {count}/{count}?" if en else f"¿Harás {count} de {count}?",
                 symbol=remaining, progress=remaining/HOOK_SECONDS, **theme)


def round_progress(d, index, total, level, accent, reveal):
    label(d,level.upper(),215,324,240,54,36,accent,3)
    step = 552 / total
    for i in range(total):
        x = round(360 + step*i)
        end = round(360 + step*(i+1)) - 8
        active = i == index
        color = (GREEN if reveal else accent) if active else "white" if i < index else "#475482"
        h = 16 if active else 11
        d.rounded_rectangle((x,324-h,end,324+h),h,color,INK,4)
        if active:
            star(d,(x+end)/2,324,12,INK,5)


def card(title, prompt, options, correct, index, total, reveal=False, pic=None,
         photos=None, note="", wide=False, style="Órbita", bg=None, accent=None,
         serif=False, seconds=5, level=""):
    base,tint,radius = STYLES[style]
    accent = accent or tint
    im = background(wide,style,bg or base).copy()
    d = ImageDraw.Draw(im)
    x,y = (960,116) if wide else (500,223)
    left = x-411
    tile(d,(left,y-52,x+148,y+50),accent,50,6)
    label(d,title.upper(),x-132,y,500,70,44,INK)
    tile(d,(x+168,y-52,x+411,y+50),INK,50,6)
    label(d,f"{index+1:02} / {total:02}",x+289,y,208,65,46)
    if not wide and 1 < total <= 10:
        round_progress(d,index,total,level,accent,reveal)
    else:
        d.rounded_rectangle((x+202,y+32,x+376,y+39),3,"#425080")
        d.rounded_rectangle((x+202,y+32,x+202+174*(index+1)/total,y+39),3,accent)
        label(d,level.upper(),315 if wide else x,118 if wide else 320,410,58,36,accent,3)
    if wide:
        label(d,prompt,x,302,1610,206,82,"white",6,serif)
    elif pic is not None:
        label(d,prompt,x,463,823,199,70,"white",5,serif)
        if isinstance(pic,int):
            d.line((146,697,850,697),INK,10)
            for k in range(9):
                r = 37 if k in (0,pic) else 19
                px = 146+88*k
                d.ellipse((px-r,697-r,px+r,697+r),GOLD if not k else accent if k==pic else "white",INK,5)
        else:
            photo(im,pic,x,689,720,192)
    else:
        label(d,prompt,x,548,824,357,95,"white",7,serif)
    n = len(options)
    grid = wide or bool(photos)
    start = 448 if wide else 836 if pic is not None else 796
    end = 793 if wide else 1394
    rows = math.ceil(n/2) if grid else n
    step = (end-start)/rows
    for j,(letter,value) in enumerate(options.items()):
        row = j//2 if grid else j
        width = 805 if wide else 393 if photos else 825
        cx = x + ((j%2)-.5)*(width+36) if grid else x
        cy = round(start+step*(row+.5)-6)
        height = int(step)-30
        l,t = int(cx-width/2),int(cy-height/2)
        right = l+width
        good = reveal and correct==letter
        fill = GREEN if good else "#abb9d1" if reveal else "#fffdf6"
        tile(d,(l,t,right,t+height),fill,min(radius,height//2))
        if photos:
            photo(im,photos[letter],cx,cy-26,width-70,height-108)
            label(d,value if reveal else f"Opción {letter}",cx,t+height-37,width-28,57,38,INK,serif=serif)
            if reveal:
                tile(d,(l+10,t+9,l+70,t+69),INK,30,0)
                label(d,letter,l+40,t+39,52,48,34)
        else:
            r = min(54,height//2-13)
            bx = l+79
            d.ellipse((bx-r,cy-r,bx+r,cy+r),INK if good else COLORS[j],INK,5)
            label(d,letter,bx,cy,80,r*1.6,56,GREEN if good else INK)
            if good:
                d.line([(right-98,cy),(right-81,cy+16),(right-49,cy-18)],INK,12,joint="curve")
            label(d,value,cx+24 if good else cx+59,cy,width-(275 if good else 205),
                  height-27,61,INK,serif=serif)
        if good:
            for side in (-1,1):
                star(d,cx+side*(width//2-4),cy-27,26,GOLD)
    if reveal:
        bottom = 904 if wide else 1490
        tile(d,(x-411,bottom-72,x+411,bottom+72),INK,42,4)
        label(d,note or "¡CORRECTO!",x,bottom,775,118,48,GREEN)
    elif not wide and seconds is not None:
        overlay = clock(seconds,seconds=seconds,accent=accent)
        im.paste(overlay,(100,1420),overlay)
    return im


def clock(countdown,wide=False,seconds=5,accent=GOLD,urgent="#ff7967"):
    im = Image.new("RGBA",(1000,220) if wide else (800,156))
    d = ImageDraw.Draw(im)
    w = im.width
    y = 88 if wide else 30
    color = urgent if countdown <= 2 else accent
    d.rounded_rectangle((0,y-23,w-1,y+23),23,INK)
    x = 22 + round((w-44)*min(1,max(0,countdown/seconds)))
    d.rounded_rectangle((7,y-16,x+15,y+16),16,color)
    for i in range(1,math.ceil(seconds)):
        mark = 22 + round((w-44)*i/seconds)
        d.line((mark,y-15,mark,y+15),"#384573",4)
    pulse = (countdown % 1) ** 4
    r = 15 + round(6*pulse)
    d.ellipse((x-r,y-r,x+r,y+r),"white",INK,4)
    tile(d,(w/2-106,y+31,w/2+106,y+119),INK,42,0)
    label(d,f"{max(0,math.ceil(countdown))} s",w/2,y+74,190,69,55+round(8*pulse),color)
    return im


def save_clock_frames(folder, seconds, accent=GOLD):
    """Un único reloj para todas las preguntas del mismo vídeo."""
    for i in range(30*seconds):
        clock(seconds-i/30,seconds=seconds,accent=accent).save(folder/f"clock_{i:03}.png",compress_level=1)
    return folder/"clock_%03d.png"
