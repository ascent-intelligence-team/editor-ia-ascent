"""EJEMPLO REAL (se copia a la carpeta de trabajo y se adapta; no corre tal cual sin su paquete).
MarcaA ARG G20 «Última oportunidad» (14-12): 1 proyecto de CapCut con 3 líneas de tiempo COMPLETAS (hook + cuerpo).
Copia la edición de España (carteles Poppins navy/rojo/blanco, pantalla dividida en H2 y H3, Burn entre tomas).
  python -P armar_g20.py [--solo-plan]"""
import glob, os, sys
E = os.getcwd().replace("\\", "/")                      # se corre PARADO en la carpeta de trabajo (ahí están paquete/, aroll/, palabras.json)
HERR = os.environ.get("EDITOR_IA_HERR") or os.path.expanduser("~/.claude/skills/editor-ia-ascent/herramientas").replace("\\", "/")
sys.path.insert(0, HERR)
exec(open(HERR + "/base.py", encoding="utf-8").read())

NAME = "MarcaA ARG G20 14-12"
V = 1.18                                   # España va más rápido: así los 3 quedan de ~12 a 14,5 s (tope 15)
EMOD = E + "/paquete/4 EMOJIS IPHONE/"
NAVY, ROJO, BLANCO = (10, 31, 64), (196, 28, 36), (255, 255, 255)
CLIC = rutas.CLIC
BR = glob.glob(E + "/paquete/2 B-ROLL*")[0].replace("\\", "/") + "/"


def uno(p):
    return glob.glob(p)[0].replace("\\", "/")


A = {k: uno(f"{E}/aroll/{k}*.mp4") for k in ("01", "02", "04", "06", "B2", "B5")}
HAB = {k: uno(f"{E}/paquete/1 CLIPS HABLADOS/{k}*.mp4") for k in ("01", "02", "03", "04", "05", "06")}
CORTE = {"01": [(0.15, 3.56), (3.64, 5.64)], "02": [(0.44, 1.42), (1.88, 3.84)], "03": [(0.78, 4.10)],
         "04": [(0.14, 4.88)], "05": [(0.83, 2.54)], "06": [(0.28, 4.02), (4.42, 5.72)]}


def cartel(txt, emo, fondo, cy, nombre, tam=76):
    """Jeis 19-12: los carteles van BLANCOS con letra negra (el azul de la referencia no); el rojo de oferta queda."""
    from carteles import cartel as _c
    return _c(txt, f"{E}/carteles/{nombre}.png", "rojo" if fondo == ROJO else "blanco", emo, cy, tam, carpetas_emoji=[EMOD])


def voz_wav(k):
    """voz sola de un clip tapado (05 y 03), ya recortada y a la misma velocidad; +3,5 dB = el ×1,5 que el estilo le da al resto."""
    a, b = CORTE[k][0]
    o = f"{E}/voz/voz {k}.wav"
    os.makedirs(E + "/voz", exist_ok=True)
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", str(a), "-t", str(b - a), "-i", HAB[k], "-vn",
                    "-af", f"atempo={V},afade=in:d=0.02,areverse,afade=in:d=0.04,areverse", "-ar", "48000", o], check=True)
    return o


def video(h):
    aroll, broll, sfx, subs = [], [], [], []
    t = 0.0

    def poner(k, **kw):
        nonlocal t
        ini, mapa = t, []
        for a, b in CORTE[k]:
            d = (b - a) / V
            aroll.append(dict({"file": A[k], "src_in": a, "start": round(t, 3), "dur": round(d, 3), "speed": V, "scale": 1.0,
                               "anim": None, "gain_db": 0.0, "src_out": b}, **kw))
            mapa.append((a, b, t))
            t += d
        return ini, t, mapa

    def tapado(k, archivo, src0=0.0, **kw):
        """voz de k en su propia pista; la imagen es otro clip, mudo, en la pista principal"""
        nonlocal t
        ini, (a, b) = t, CORTE[k][0]
        d = (b - a) / V
        aroll.append(dict({"file": archivo, "src_in": src0, "start": round(t, 3), "dur": round(d, 3), "speed": 1.0, "scale": 1.0,
                           "anim": None, "gain_db": -100.0, "src_out": round(src0 + d, 3)}, **kw))
        sfx.append({"file": voz_wav(k), "start": round(t, 3), "volume_db": 3.5, "full": True, "why": "voz " + k})
        t += d
        return ini, t, [(a, b, ini)]

    def al(mapa, x):
        m = min(mapa, key=lambda m: 0 if m[0] <= x <= m[1] else min(abs(x - m[0]), abs(x - m[1])))
        return m[2] + (min(max(x, m[0]), m[1]) - m[0]) / V

    def sub(k, texto, mapa):
        s = subs_de(texto, PAL[HAB[k]], lambda x: al(mapa, x), 4)
        s[0]["start"] = round(mapa[0][2], 3)
        for p, q in zip(s, s[1:]):
            p["end"] = q["start"]
        s[-1]["end"] = round(mapa[-1][2] + (mapa[-1][1] - mapa[-1][0]) / V, 3)
        subs.extend(s)
        return s

    def car(txt, emo, col, cy, a, b, nombre, clic=True):
        broll.append({"file": cartel(txt, emo, col, cy, nombre), "kind": "full", "start": round(a, 3), "dur": round(b - a, 3),
                      "scale": 1.0, "tx": 0.0, "ty": 0.0, "tapa": True})
        if clic and a > 0.3:
            sfx.append({"file": CLIC, "start": round(a, 3), "volume_db": -14, "why": "cartel"})

    if h == 1:
        _, fin_h, m = poner("01")
        sub("01", "última oportunidad|para deshinchar|tu panza cervecera|con un 40 %|de descuento", m)
    elif h == 2:
        _, fin_h, m = poner("02", crop=(0.0, 0.2, 1.0, 0.7), ty=-0.5)
        broll.append({"file": BR + "B3 H2 arriba frasco.mp4", "kind": "full", "start": 0.0, "dur": round(fin_h, 3), "scale": 1.0,
                      "tx": 0.0, "ty": 0.5, "crop": (0.0, 0.23, 1.0, 0.73), "tapa": True})
        sub("02", "solo por hoy|y quedan|muy pocas unidades", m)
        car("-40% SOLO HOY", "1f4a5", ROJO, 135, 0, fin_h, "h2", False)
    else:
        _, fin_h, m = tapado("03", A["B5"], crop=(0.0, 0.3, 1.0, 0.8), ty=-0.5)
        broll.append({"file": BR + "B4 H3 arriba ultimos dos.mp4", "kind": "full", "start": 0.0, "dur": round(fin_h, 3), "scale": 1.0,
                      "tx": 0.0, "ty": 0.5, "crop": (0.0, 0.24, 1.0, 0.74), "tapa": True})
        sub("03", "si hace rato|que venís pensando|en probarlo|es ahora|o nunca", m)
        car("Ahora o nunca", "1f6a8", BLANCO, 135, 0, fin_h, "h3", False)
    # ---- cuerpo
    c0, c1, m = poner("04")
    sub("04", "ahora mismo|marcaa|tiene un|40 % de descuento|y envío gratis", m)
    b1a, b1b = al(m, 1.60), al(m, 3.56)      # «un 40% de descuento»
    broll.append({"file": BR + "B1 descuento.mp4", "kind": "full", "start": round(b1a, 3), "dur": round(b1b - b1a, 3), "scale": 1.0,
                  "tx": 0.0, "ty": 0.0, "tapa": True})
    if h == 1:
        car("Última oportunidad", "23f0", BLANCO, 240, 0, b1a, "h1", False)
    car(*(("40% DESCUENTO", "1f4a5", BLANCO) if h == 2 else ("-40% SOLO HOY", "1f4a5", ROJO)), 330, b1a, b1b, f"desc{h}")
    car("Envío gratis", "1f4e6", ROJO, 240, b1b, c1, "envio")
    s0, s1, m = tapado("05", A["B2"], 0.1)
    sub("05", "el stock|es muy limitado", m)
    car("Stock limitado", "26a0", BLANCO, 270, s0, s1, "stock")
    f0, f1, m = poner("06")
    sub("06", "si estás viendo|este video|es que|todavía queda|pero ojo|se termina pronto", m)
    pr = al(m, 4.42)
    car("Ahora o nunca", "1f6a8", BLANCO, 240, f0, pr, "ahora")
    car("Se termina pronto", "23f3", BLANCO, 240, pr, f1, "pronto")
    for s in subs:
        s["text"] = s["text"].replace(" %", "%")
    return dict(aroll=aroll, broll=broll, sfx=sfx, subs=subs, dur=t, hook=fin_h)


def main():
    out = E + "/EDICION"
    caps = []
    mus = E + "/musica/musica H1.wav"
    vdb = np.mean([lufs(HAB[k]) for k in ("01", "04", "06")]) + 3.5
    for h in (1, 2, 3):
        R = video(h)
        o = out if h == 1 else f"{out}/_H{h}"
        os.makedirs(o, exist_ok=True)
        plan = {"name": NAME if h == 1 else f"{NAME} H{h}", "fps": 30, "width": W, "height": H, "duration": round(R["dur"], 3), "speed": 1.0,
                "aroll": R["aroll"], "broll": R["broll"], "subs": [dict(s, y=960) for s in R["subs"]], "hook": None, "textos": [], "pip": [],
                "music": {"file": mus, "volume_db": round(vdb - 13 - lufs(mus), 1), "name": "música"}, "sfx": R["sfx"],
                "sub_style": "tiktok", "sub_mayusculas": False, "words": [], "unused_brolls": []}
        pf = o + "/plan.json"
        json.dump(plan, open(pf, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"H{h}: {R['dur']:.2f} s (hook {R['hook']:.2f}) · música {plan['music']['volume_db']} dB ·",
              " / ".join(f"{s['start']:.2f} {s['text']}" for s in R["subs"]), flush=True)
        if "--solo-plan" in sys.argv:
            continue
        d = f"{o}/_work/capcut_draft"
        shutil.rmtree(d, ignore_errors=True)
        subprocess.run(PY + [K + "/capcut_draft.py", "--plan", pf, "--out", d, "--name", plan["name"]], check=True)
        cap = o + "/capcut"
        shutil.rmtree(cap, ignore_errors=True)
        os.makedirs(cap)
        src = os.path.join(d, plan["name"]) if os.path.isdir(os.path.join(d, plan["name"])) else d
        shutil.copytree(src, f"{cap}/{plan['name']}")
        shutil.copy(os.path.join(os.path.dirname(src), "root_entry.json"), cap)
        json.dump({"formato": "ugc"}, open(o + "/formato.json", "w"))
        subprocess.run(PY + [rutas.ESTILO, cap, "--sin-zoom", "--subs", "tiktok", "--fuente", "tiktok-bold", "--palabras", "5",
                             "--respetar-cortes", "--subs-y", "-0.46"], check=True)
        # España: en la pantalla dividida del hook 2 el subtítulo va sobre la unión, no tapándole la boca ni el frasco
        if h == 2:
            for f in [f"{cap}/{plan['name']}/draft_content.json"] + glob.glob(f"{cap}/{plan['name']}/Timelines/*/draft_content.json"):
                dd = json.load(open(f, encoding="utf-8"))
                T = {m["id"] for m in dd["materials"]["texts"] if m.get("type") == "subtitle"}
                for tr in dd["tracks"]:
                    for s in tr["segments"]:
                        if s["material_id"] in T and s["target_timerange"]["start"] / 1e6 < R["hook"] - 0.05:
                            s["clip"]["transform"]["y"] = 0.0
                json.dump(dd, open(f, "w", encoding="utf-8"), ensure_ascii=False)
        caps.append(f"{cap}/{plan['name']}")
    if caps:
        subprocess.run(PY + [K + "/hooks_en_proyecto.py", *caps, "--con-cuerpo"], check=True)


main()
