"""EJEMPLO REAL (se copia a la carpeta de trabajo y se adapta; no corre tal cual sin su paquete).
MARCA B 19-12 (CBO6): G93, G95, G96 como CLON de su referencia, en CapCut.

  python -P armar_19.py [G93 G95 G96] [--solo-plan]   → EDICION/<Gxx>/capcut/<nombre>  (después instalar_capcut_mac.py)

- TABACO (Meta): pip sobre «puro/puros/picadura» en la voz (censurar.py). El difuminado de los puros va en SU PROPIA
  capa encima de cada b-roll (_mascara/<clip>.mov, como pidió Jeis en el G53): se puede cortar o borrar donde no haga falta.
  Ningún texto en pantalla dice «puro/puros/picadura» (esas palabras se saltean en los subtítulos).
- G93: él a cámara; en los b-roll queda chico abajo a la izquierda con «Quitar fondo» de CapCut. Subtítulo de a UNA palabra.
- G95: voz en off + seguidilla de planos; arranca con la web REAL (Línea Pocket) y el comentario sin nombre ni foto.
- G96: manifiesto sin persona; palabra por palabra en rojo con brillo y serifa; cinta arriba que corre.
"""
import glob, os, sys
E = os.getcwd().replace("\\", "/")                      # se corre PARADO en la carpeta de trabajo (ahí están paquete/, aroll/, palabras.json)
HERR = os.environ.get("EDITOR_IA_HERR") or os.path.expanduser("~/.claude/skills/editor-ia-ascent/herramientas").replace("\\", "/")
sys.path.insert(0, HERR)
exec(open(HERR + "/base.py", encoding="utf-8").read())

TABACO = re.compile(r"^(puros?|picadura|cigarros?|habanos?)$", re.I)
SERIF = rutas.fuente("timesbd.ttf")


def limpio(w):
    return re.sub(r"^[^\w$+]+|[^\w%+]+$", "", w)          # puntuación de los bordes («35.900» queda entero)


def es_tabaco(w):
    return bool(TABACO.match(limpio(w).lower()))


def unir_numeros(ws):
    """Whisper parte «35.900» en «35» «.900» y «10 %»: se juntan (con el tiempo de las dos)."""
    out = []
    for w in ws:
        w = dict(w)
        if out and (w["w"].startswith(".") and w["w"][1:2].isdigit() or w["w"].startswith("%")):
            out[-1] = dict(out[-1], w=out[-1]["w"] + w["w"], e=w["e"])
            continue
        out.append(w)
    return out


def subs_palabra(ws, desde=0.0, cambios=None):
    """Una palabra por subtítulo; las de tabaco no se escriben. ws con s/e en la línea de tiempo."""
    subs = []
    for w in unir_numeros(ws):
        if es_tabaco(w["w"]):
            continue
        t = limpio(w["w"]).strip()
        if cambios:
            t = cambios.get(t.lower(), t)
        if t:
            subs.append({"text": t, "start": round(w["s"] + desde, 3), "end": round(w["e"] + desde, 3)})
    junt = []                                  # «con [pip] con»: la misma palabra seguida va en uno solo
    for x in subs:
        if junt and junt[-1]["text"].lower() == x["text"].lower():
            junt[-1]["end"] = x["end"]
        else:
            junt.append(x)
    subs = junt
    for a, b in zip(subs, subs[1:]):
        if b["start"] - a["end"] < 1.3:        # el hueco del pip (palabra salteada) no queda sin subtítulo
            a["end"] = b["start"]
    if subs:
        subs[-1]["end"] += 0.3
    return subs


def subs_grupos(ws, maxp=3, antes=(), desde=0.0):
    """De a 2-3 palabras, cortando donde hay puntuación (y antes de `antes` cuando la voz no puntúa); sin tabaco."""
    subs, g = [], []
    ws = unir_numeros(ws)
    for i, w in enumerate(ws):
        if g and w["s"] >= desde and limpio(w["w"]).lower() in antes:
            subs.append({"text": " ".join(limpio(x["w"]) for x in g), "start": g[0]["s"], "end": g[-1]["e"]})
            g = []
        if not es_tabaco(w["w"]):
            g.append(w)
        corta = w["w"][-1:] in ".,?!" or i == len(ws) - 1 or len(g) >= maxp
        if corta and g:
            subs.append({"text": " ".join(limpio(x["w"]) for x in g), "start": g[0]["s"], "end": g[-1]["e"]})
            g = []
    for a, b in zip(subs, subs[1:]):
        if b["start"] - a["end"] < 0.6:
            a["end"] = b["start"]
    return subs


def lento(f, slot):
    """Si el clip es más corto que su tramo, una copia más lenta (setpts) en _lento/ (también su capa de difuminado)."""
    d = dur(f)
    if d - 0.05 >= slot:
        return f
    k = slot / (d - 0.05) + 0.01
    o = os.path.join(os.path.dirname(f), "_lento", os.path.basename(f))
    os.makedirs(os.path.dirname(o), exist_ok=True)
    if not os.path.exists(o) or os.path.getmtime(o) < os.path.getmtime(f):
        cod = ["-c:v", "prores_ks", "-profile:v", "4444", "-pix_fmt", "yuva444p10le"] if f.endswith(".mov") else \
              ["-c:v", "libx264", "-crf", "15", "-pix_fmt", "yuv420p"]
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", f, "-an", "-vf", f"setpts={k:.4f}*PTS"] + cod + [o],
                       check=True)
    return o.replace("\\", "/")


def mascara(f):
    m = os.path.join(os.path.dirname(f), "_mascara", os.path.splitext(os.path.basename(f))[0] + ".mov").replace("\\", "/")
    if not os.path.exists(m) and "--solo-plan" not in sys.argv:
        raise SystemExit(f"PARADO: falta la capa de difuminado {m} (correr censurar.py y capa_mascara.py)")
    return m


def con_capa(f, start, slot, **kw):
    """El b-roll SIN difuminar + encima su capa de difuminado (mismo tramo). Devuelve [b-roll, capa]."""
    v, m = lento(f, slot), mascara(f)
    m = lento(m, slot) if os.path.exists(m) else m
    b = dict({"file": v, "kind": "full", "start": round(start, 3), "dur": round(slot, 3), "tapa": True}, **kw)
    return [b, dict(b, file=m)]


def tramo(ws, primera, ultima=None, desde=0.0):
    """(inicio, fin) de la frase de la voz que va de `primera` a `ultima` (palabras sueltas, en orden)."""
    p = [limpio(w["w"]).lower() for w in ws]
    i = next(k for k, x in enumerate(p) if x == primera.lower() and ws[k]["s"] >= desde)
    j = next(k for k in range(i, len(p)) if p[k] == ultima.lower()) if ultima else i
    return ws[i]["s"], ws[j]["e"]


def tarjeta(texto_, out, ancho=820):
    """Comentario en globo blanco SIN nombre ni foto (no es un cliente real): PNG chico."""
    f = ImageFont.truetype(FONT_M, 46)
    x0, y0, x1, y1 = f.getbbox(texto_)
    ww, hh = (x1 - x0) + 70, 120
    im = Image.new("RGBA", (ww + 12, hh + 14), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    dr.rounded_rectangle([6, 10, ww + 6, hh + 10], radius=34, fill=(0, 0, 0, 60))
    dr.rounded_rectangle([0, 0, ww, hh], radius=34, fill=(255, 255, 255, 255))
    dr.text((35 - x0, (hh - (y1 - y0)) / 2 - y0), texto_, font=f, fill=(20, 20, 20))
    im.save(out)
    return out


def cinta(out, total, fps=30):
    """Dos franjas arriba que corren (como la ref): «Hecho a mano en Argentina · Hoja entera · Torcido a mano» en blanco
    sobre negro y «Solo +18» en rojo. MOV con transparencia de 1080 x 112."""
    if os.path.exists(out):
        return out
    f1, f2 = ImageFont.truetype(FONT_B, 34), ImageFont.truetype(FONT_B, 30)
    t1 = "HECHO A MANO EN ARGENTINA  ·  HOJA ENTERA  ·  TORCIDO A MANO  ·  "
    t2 = "SOLO +18  ·  "
    w1, w2 = int(f1.getlength(t1)), int(f2.getlength(t2))
    tira1 = Image.new("RGBA", (w1 * 2, 56), (0, 0, 0, 255))
    tira2 = Image.new("RGBA", (w2 * 12, 50), (0, 0, 0, 200))
    for k in range(2):
        ImageDraw.Draw(tira1).text((k * w1, 9), t1, font=f1, fill=(255, 255, 255))
    for k in range(12):
        ImageDraw.Draw(tira2).text((k * w2, 8), t2, font=f2, fill=(230, 30, 30))
    tmp = out + "_f"
    os.makedirs(tmp, exist_ok=True)
    n = int(total * fps) + 1
    v = 70.0                                  # px por segundo
    for i in range(n):
        im = Image.new("RGBA", (W, 112), (0, 0, 0, 0))
        x1 = int(i * v / fps) % w1
        x2 = int(i * v / fps) % w2
        im.alpha_composite(tira1.crop((x1, 0, x1 + W, 56)), (0, 0))
        im.alpha_composite(tira2.crop((w2 * 6 - x2, 0, w2 * 6 - x2 + W, 50)), (0, 60))
        im.save(f"{tmp}/{i:05d}.png")
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-framerate", str(fps), "-i", f"{tmp}/%05d.png",
                    "-c:v", "prores_ks", "-profile:v", "4444", "-pix_fmt", "yuva444p10le", out], check=True)
    shutil.rmtree(tmp, ignore_errors=True)
    return out


def voz(g):
    f = f"{E}/{g}/1 VOZ EN OFF/{g}-voz.mp3"
    w = f"{E}/{g}/1 VOZ EN OFF/_censurado/{g}-voz.wav"
    if not os.path.exists(w):
        raise SystemExit(f"PARADO: falta la voz con pip {w}")
    return f, w, PAL[f]


def aroll_vo(clips):
    """Voz en off: la fila de imágenes va en la pista principal (sin sonido), cada una a lo que dura su tramo."""
    return [{"file": lento(f, b - a), "src_in": 0.0, "start": round(a, 3), "dur": round(b - a, 3), "speed": 1.0, "scale": 1.0,
             "anim": None, "gain_db": -100.0, "src_out": round(b - a, 3)} for f, a, b in clips]


# ------------------------------------------------------------------ G93
def g93(work):
    d = E + "/G93"
    hab = d + "/1 CLIPS HABLADOS"
    aroll, lim, linea, t0 = [], {}, [], 0.0
    for n in ["01 C1", "02 C2", "03 C3", "04 C4", "05 C5", "06 C6", "07 C7", "08 C8", "09 C9"]:
        f = f"{hab}/{n}.mp4"
        cen = f"{hab}/_censurado/{n}.mp4"
        if not os.path.exists(cen):
            raise SystemExit(f"PARADO: falta {cen}")
        ini, mapa = t0, []
        for a, b in tramos(f):
            aroll.append({"file": cen, "src_in": round(a, 3), "start": round(t0, 3), "dur": round(b - a, 3), "speed": 1.0,
                          "scale": 1.0, "anim": None, "gain_db": 0.0, "src_out": round(b, 3)})
            mapa.append((a, b, t0))
            t0 += b - a
        for w in PAL[f]:
            def al(t):
                for a, b, s in mapa:
                    if a - 0.05 <= t <= b + 0.05:
                        return s + min(max(t - a, 0), b - a)
                a, b, s = min(mapa, key=lambda m: min(abs(t - m[0]), abs(t - m[1])))   # palabra pegada al borde del corte
                if min(abs(t - a), abs(t - b)) < 0.35:
                    return s + (0 if t < a else b - a)
                return None
            s, e = al(w["s"]), al(w["e"])
            if s is not None and e is not None:
                linea.append({"w": w["w"], "s": s, "e": e})
        lim[n] = (ini, t0)
    total = t0
    br = d + "/2 B-ROLL (sin voz)/"
    tramos_b = [("01 B1.mp4", lim["01 C1"][0] + 2.0, lim["01 C1"][1]),
                ("02 B2.mp4", *lim["02 C2"]),
                ("03 B3.mp4", lim["03 C3"][0], min(lim["03 C3"][0] + 4.95, lim["04 C4"][1] - 1.2)),
                ("04 B4.mp4", *lim["05 C5"]),
                ("05 B5.mp4", *lim["06 C6"]),
                ("06 B6.mp4", *lim["07 C7"])]
    broll, pip = [], []
    for f, a, b in tramos_b:
        broll += con_capa(br + f, a, b - a)
        for s in aroll:                       # él chico abajo a la izquierda, sin fondo («Quitar fondo» de CapCut)
            x0, x1 = max(a, s["start"]), min(b, s["start"] + s["dur"])
            if x1 - x0 > 0.04:
                k = sum(1 for q in pip if os.path.basename(q["file"]).startswith(os.path.basename(s["file"])[:5]))
                fpip = s["file"]
                if k:       # el control del kit no deja el mismo archivo más de 2 veces: cada tramo con su copia
                    fpip = f"{hab}/_chico/{os.path.basename(s['file'])[:-4]} ({k + 1}).mp4"
                    os.makedirs(os.path.dirname(fpip), exist_ok=True)
                    if not os.path.exists(fpip):
                        shutil.copy(s["file"], fpip)
                pip.append({"file": fpip, "src_in": round(s["src_in"] + x0 - s["start"], 3), "start": round(x0, 3),
                            "dur": round(x1 - x0, 3), "speed": 1.0, "scale": 0.5, "x": -0.5, "y": -0.5, "cutout": True})
    # 09 C9: PANTALLA PARTIDA: arriba el señor feliz con el Robusto (B7), abajo él (su cara: la mitad de arriba del cuadro)
    a, b = lim["09 C9"]
    for s in aroll:
        if s["start"] >= a - 1e-3:
            s.update(crop=(0.0, 0.05, 1.0, 0.55), ty=-0.5, scale=1.0)
    broll += con_capa(br + "07 B7.mp4", a, b - a, crop=(0.0, 0.25, 1.0, 0.75), ty=0.5, scale=1.0)
    subs = subs_palabra(linea, cambios={"pocket": "Pocket", "bag": "Box"})
    ws9 = [w for w in linea if w["s"] >= a]
    e0 = next(w["s"] for w in ws9 if limpio(w["w"]).lower() == "envío")
    txt = [texto("Envío gratis desde $100.000", e0, total, "rojo", y=0.3, scale=0.5)]
    return {"aroll": aroll, "broll": broll, "pip": pip, "subs": subs, "textos": txt, "duration": total, "music": None,
            "estilo": ["--subs", "normal", "--palabras", "1", "--respetar-cortes", "--mayusculas", "--subs-y", "0.08",
                       "--subs-escala", "0.95"], "negro": ["Envío gratis desde $100.000"]}


# ------------------------------------------------------------------ G95
def g95(work):
    d = E + "/G95"
    vf, vw, ws = voz("G95")
    fin = ws[-1]["e"] + 0.35
    br = d + "/2 B-ROLL (sin voz)/"
    T = lambda p, u=None, desde=0.0: tramo(ws, p, u, desde)       # noqa: E731
    cortes = [("00 WEB.mp4", 0.0), ("01 P2.mp4", T("desafío")[0]), ("02 P3.mp4", T("el", None, 7.0)[0]),
              ("03 P4.mp4", T("no", None, 11.0)[0]), ("04 P5 con web.mp4", T("el", None, 13.5)[0]),
              ("05 P6.mp4", T("todavía")[0]), ("06 P7.mp4", T("y", None, 22.5)[0]), ("07 P8.mp4", T("y", None, 27.3)[0]),
              ("08 P9.mp4", T("torcido")[0]), ("09 P10.mp4", T("humedad")[0]), ("10 P11.mp4", T("para", None, 41.0)[0])]
    clips = [(br + f, a, (cortes[i + 1][1] if i + 1 < len(cortes) else fin)) for i, (f, a) in enumerate(cortes)]
    aroll, broll = [], []
    for f, a, b in clips:
        x, capa = con_capa(f, a, b - a)
        aroll.append({"file": x["file"], "src_in": 0.0, "start": x["start"], "dur": x["dur"], "speed": 1.0, "scale": 1.0,
                      "anim": None, "gain_db": -100.0, "src_out": x["dur"]})
        broll.append(capa)
    a, b = 0.0, T("desafío")[0]
    broll.append({"file": tarjeta("Bajen el precio y quizás pruebo", work + "/comentario.png"), "kind": "popup",
                  "start": 0.0, "dur": round(b, 3), "scale": 0.62, "tx": 0.0, "ty": 0.42, "tapa": True, "sin_tope": True})
    subs = subs_grupos(ws, 3, antes=("hoja", "tripa", "torcido", "liga", "humedad",
                                      "torcidos", "para", "hecho", "si", "toca"), desde=29.1)
    for x in subs:
        x["text"] = (x["text"].replace("burley", "Burley").replace("criollo", "Criollo").replace("argentina", "Argentina")
                     .replace("toca el", "tocá el").replace("probarlo", "probalo"))
    e0, _ = T("envío")
    txt = [texto("Envío gratis desde $100.000", e0, T("conviene")[1], "rojo", y=0.2, scale=0.5)]
    sfx = [{"file": vw, "start": 0.0, "volume_db": 0, "full": True, "why": "voz en off (con pip)"}]
    return {"aroll": aroll, "broll": broll, "subs": subs, "textos": txt, "duration": fin, "sfx": sfx,
            "music": musica(MUS + "marcab-jazzy-bar-abydos.mp3", lufs(vw), bajo=15.0),
            "estilo": ["--subs", "normal", "--palabras", "3", "--respetar-cortes", "--subs-y", "-0.34",
                       "--subs-escala", "0.5"], "negro": ["Envío gratis desde $100.000"]}


# ------------------------------------------------------------------ G96
def g96(work):
    d = E + "/G96"
    vf, vw, ws = voz("G96")
    fin = ws[-1]["e"] + 2.2
    br = d + "/2 B-ROLL (sin voz)/"
    T = lambda p, u=None, desde=0.0: tramo(ws, p, u, desde)       # noqa: E731
    cortes = [("01 S1.mp4", 0.0), ("02 S2.mp4", T("mi")[0]), ("03 S3.mp4", T("tripa")[0]), ("04 S4.mp4", T("sin")[0]),
              ("05 S5.mp4", T("cada")[0]), ("06 S6.mp4", T("la", None, 30.6)[0]), ("07 S7a.mp4", T("dejá")[0]),
              ("08 S7b.mp4", T("solo")[0])]
    clips = [(br + f, a, (cortes[i + 1][1] if i + 1 < len(cortes) else fin)) for i, (f, a) in enumerate(cortes)]
    aroll, broll = [], []
    for f, a, b in clips:
        x, capa = con_capa(f, a, b - a)
        aroll.append({"file": x["file"], "src_in": 0.0, "start": x["start"], "dur": x["dur"], "speed": 1.0, "scale": 1.0,
                      "anim": None, "gain_db": -100.0, "src_out": x["dur"]})
        broll.append(capa)
    broll.append({"file": cinta(work + "/cinta.mov", fin), "kind": "full", "start": 0.0, "dur": round(fin, 3),
                  "scale": 1.0, "tx": 0.0, "ty": round((960 - 56) / 960, 4), "tapa": True})
    subs = subs_palabra(ws, cambios={"más": "+", "18": "18"})
    for k, s in enumerate(subs):                 # «Solo más 18» → SOLO +18
        if s["text"] == "+" and k + 1 < len(subs) and subs[k + 1]["text"] == "18":
            s["text"], s["end"] = "+18", subs[k + 1]["end"]
            subs[k + 1]["text"] = ""
        elif s["text"] == "+":
            s["text"] = "más"
    subs = [s for s in subs if s["text"]]
    s4 = (T("sin")[0], T("cada")[0])
    txt = [texto("No es tu culpa", T("y", None, 6.4)[0], T("mi")[0], "normal", y=0.72, scale=0.7),
           texto("Hoja Entera", *s4, "normal", y=0.72, scale=0.7),
           texto("Hoja entera · Torcido a mano", T("solo")[0] + 0.1, fin, "normal", y=0.72, scale=0.62)]
    sfx = [{"file": vw, "start": 0.0, "volume_db": 0, "full": True, "why": "voz en off (con pip)"}]
    return {"aroll": aroll, "broll": broll, "subs": subs, "textos": txt, "duration": fin, "sfx": sfx,
            "music": musica(MUS + "marcab-film-noir-noirtales.mp3", lufs(vw), bajo=14.0),
            "estilo": ["--subs", "normal", "--palabras", "1", "--respetar-cortes", "--mayusculas", "--fuente", "timesbd.ttf",
                       "--subs-y", "0.55", "--subs-escala", "0.9"], "rojo_brillo": True,
            "serif": ["No es tu culpa", "Hoja Entera", "Hoja entera · Torcido a mano"]}


VIDEOS = {"G93": ("MarcaB G93 19-12", g93), "G95": ("MarcaB G95 19-12", g95), "G96": ("MarcaB G96 19-12", g96)}


def retoques(P, R):
    """Carteles en caja negra; G96: palabras rojas con brillo (sombra roja difusa) y carteles con serifa."""
    for f in glob.glob(P + "/draft_content.json") + glob.glob(P + "/Timelines/*/draft_content.json"):
        d = json.load(open(f, encoding="utf-8"))
        n = 0
        for m in d["materials"]["texts"]:
            c = json.loads(m["content"])
            if c["text"] in R.get("negro", []):
                m["background_color"] = "#000000"
                n += 1
            if R.get("rojo_brillo") and m.get("type") == "subtitle":
                for st in c["styles"]:
                    st["fill"] = {"alpha": 1.0, "content": {"render_type": "solid", "solid": {"alpha": 1.0, "color": [0.92, 0.08, 0.08]}}}
                    st["shadows"] = [{"thickness_projection_angle": -45, "thickness_projection_enable": False,
                                      "diffuse": 0.25, "alpha": 0.95, "distance": 0, "angle": 0,
                                      "thickness_projection_distance": 0,
                                      "content": {"render_type": "solid", "solid": {"color": [1.0, 0.1, 0.1]}}}]
                m.update(text_color="#EB1414", has_shadow=True, shadow_color="#FF1A1A", shadow_alpha=0.95,
                         shadow_smoothing=0.99, shadow_distance=0.0)
                m["content"] = json.dumps(c, ensure_ascii=False)
                n += 1
            if c["text"] in R.get("serif", []):
                m["font_path"] = SERIF
                for st in c["styles"]:
                    st.setdefault("font", {})["path"] = SERIF
                    st["font"]["id"] = ""
                m["content"] = json.dumps(c, ensure_ascii=False)
                n += 1
        if n:
            json.dump(d, open(f, "w", encoding="utf-8"), ensure_ascii=False)


def main():
    for g in ([a for a in sys.argv[1:] if not a.startswith("--")] or list(VIDEOS)):
        name, fn = VIDEOS[g]
        out = f"{E}/EDICION/{g}"
        work = out + "/_work"
        os.makedirs(work, exist_ok=True)
        R = fn(work)
        plan = {"name": name, "fps": 30, "width": W, "height": H, "duration": round(R["duration"], 3), "speed": 1.0,
                "aroll": R["aroll"], "broll": R["broll"], "subs": [dict(s, y=960) for s in R["subs"]],
                "hook": None, "textos": R["textos"], "pip": R.get("pip", []), "music": R["music"], "sfx": R.get("sfx", []),
                "sub_style": "tiktok", "sub_mayusculas": False, "words": [], "unused_brolls": []}
        pf = out + "/plan.json"
        json.dump(plan, open(pf, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        with open(out + "/SUBTITULOS.txt", "w", encoding="utf-8") as f:
            f.write("\n".join(f"{s['start']:6.2f}-{s['end']:6.2f}  {s['text']}" for s in R["subs"]))
        print(f"{g}: {plan['duration']:.2f} s · {len(plan['aroll'])} cortes · {len(plan['broll'])} b-roll/capas · "
              f"{len(plan['pip'])} él chico · {len(plan['subs'])} subtítulos", flush=True)
        if "--solo-plan" in sys.argv:
            continue
        d = work + "/capcut_draft"
        shutil.rmtree(d, ignore_errors=True)
        r = subprocess.run(PY + [K + "/capcut_draft.py", "--plan", pf, "--out", d, "--name", name])
        if r.returncode:
            raise SystemExit(f"PARADO: capcut_draft falló en {g}")
        cap = out + "/capcut"
        shutil.rmtree(cap, ignore_errors=True)
        os.makedirs(cap)
        src = os.path.join(d, name) if os.path.isdir(os.path.join(d, name)) else d
        shutil.copytree(src, os.path.join(cap, name))
        shutil.copy(os.path.join(os.path.dirname(src), "root_entry.json"), cap)
        json.dump({"formato": "ugc"}, open(out + "/formato.json", "w"))
        r = subprocess.run(PY + [rutas.ESTILO, cap, "--sin-transiciones", "--sin-zoom", "--sin-sfx"] + R["estilo"])
        if r.returncode:
            raise SystemExit(f"PARADO: ascent_estilo falló en {g}")
        retoques(os.path.join(cap, name), R)


if __name__ == "__main__":
    main()
