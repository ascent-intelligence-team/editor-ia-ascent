"""Videos CANTADOS (formato canción, Jeis 14-12, MarcaA G15): la canción no se corta nunca.

Uso:  cancion_plan.py "<PARA EL EDITOR>" "<cancion.json>" --name "<MARCA Gx dd-mm>" [--out "<carpeta>"] [--instalar]

A diferencia de la voz en off (voz_a_tomas → ascent_editar), acá NO se quitan pausas ni «relleno»: cualquier corte en una
canción se escucha como un salto. Se arma el plan del kit (plan.json) directo:
  · la canción de cada parte entera, en su pista (pre-armada con fundidos);
  · cada clip mudo dura exactamente su frase, y el corte cae en el GOLPE de la música más cercano (±0,3 s);
    si la frase dura más que el clip, el clip va más lento (mínimo ×0,65), nunca congelado;
  · unión hook → cuerpo: el hook termina en un golpe después de su última palabra; su cola sigue 0,5 s por debajo
    del cuerpo con fundido, el cuerpo entra con un fundido corto y hay un whoosh suave en el corte: no se siente forzado;
  · subtítulos: la LETRA del guion (no lo que entendió whisper), cortada POR SENTIDO (cortar_por_sentido):
    primero en los signos de puntuación, después antes de «y / que / con / para / de…», 2-4 palabras, nunca termina en
    artículo o preposición. Los tiempos salen de whisper alineado con la letra.
Después: capcut_draft.py (cada timeline) → hooks_en_proyecto.py → ascent_estilo.py (subtítulos tiktok, transiciones con
swoosh, SIN zoom) → instalar_capcut_mac.py. Todo del kit.

cancion.json:
{ "partes": {
   "H1": {"audio": "1 CANCIÓN/H1.mp3", "hasta_letra": 14.0,
          "clips": [{"clip": "01", "letra": "Mi mujer me dejó"}, ...]},
   "H3": {..., "clips": [{"arriba": "09", "abajo": "10", "letra": "Mi tío tiene 70 años,"}, {"clip": "11", "letra": "..."}]},
   "cuerpo": {"audio": "1 CANCIÓN/CUERPO.mp3", "clips": [...]} },
  "textos": [{"clip": "06", "parte": "H2", "texto": "90 DÍAS PARA EL DIVORCIO", "y": 0.6}],
  "sub_y": 0.0 }
«|» dentro de la letra marca a mano dónde se corta el subtítulo (recomendado: revisar que cada trozo se lea solo).
«hasta_letra»: la letra se toma hasta ese segundo (H1 trae la letra dos veces).
"""
import difflib, json, os, re, shutil, subprocess, sys, unicodedata

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import rutas  # noqa: E402
KIT = rutas.KIT                # copia que viaja con la skill: el kit del editor puede traer una versión más vieja
AQUI, HERE = HERE, rutas.K     # los demás scripts (capcut_draft, voz_a_tomas…) sí salen del kit
PY = [sys.executable, "-P"]
SR = 22050
VEL_MIN = 0.65
VEL_FINAL = 0.5        # solo el último plano del video, que se queda en pantalla mientras cierra la música
LUFS = -14.0           # cada parte de la canción al mismo volumen: el salto hook → cuerpo no se nota
COLA = 0.5             # el hook sigue sonando por debajo del cuerpo (fundido)
SW = os.path.join(KIT, "sfx-ascent", "variaciones", "sw2.wav")

CORTE_ANTES = {"y", "que", "con", "para", "porque", "pero", "cuando", "como", "sin", "ni", "de", "del", "en", "a",
               "al", "por", "hace", "si", "mientras", "antes", "después", "me", "se", "lo", "la", "el", "los", "las", "un", "una"}
NO_TERMINA = {"el", "la", "los", "las", "un", "una", "de", "del", "a", "al", "en", "con", "por", "para", "y", "que", "mi",
              "tu", "su", "mis", "tus", "sus", "se", "me", "te", "lo", "le", "sin", "ni", "como", "muy", "más", "tan",
              "cada", "todo", "toda", "todos", "todas", "este", "esta", "estos", "estas", "es", "antes"}   # G13


def norm(t):
    t = unicodedata.normalize("NFD", t.lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9%]", "", t)


# ---------------------------------------------------------------- subtítulos por sentido
def cortar_por_sentido(texto, maxp=4, minp=2):
    """Corta la letra en grupos que se leen solos. Primero por puntuación; cada frase larga, en la mejor palabra
    de corte (antes de conjunción/preposición), sin dejar artículos o preposiciones colgando al final."""
    trozos = []
    for fr in re.split(r"(?<=[.,;:!?…»])\s+", texto.strip()):
        pal = fr.split()
        while len(pal) > maxp:
            mejor, puntos = None, -99
            for i in range(minp, min(maxp, len(pal) - minp + 1) + 1):   # el trozo es pal[:i]
                p = 0
                if norm(pal[i]) in CORTE_ANTES:
                    p += 3
                if norm(pal[i - 1]) in NO_TERMINA:
                    p -= 6
                if re.match(r"^\d", pal[i - 1]) or re.match(r"^(%|en)$", pal[i]) and re.match(r"^\d", pal[i - 1]):
                    p -= 4                     # «10 | en 1», «40 | %»: el número no queda colgando
                p += i * 0.4                                       # a igualdad, trozos más llenos
                if len(pal) - i < minp:
                    p -= 5
                if p > puntos:
                    mejor, puntos = i, p
            trozos.append(" ".join(pal[:mejor]))
            pal = pal[mejor:]
        if pal:
            if len(pal) < minp and trozos and len(trozos[-1].split()) + len(pal) <= maxp + 1 \
                    and not re.search(r"[.?!:»]$", trozos[-1]):
                trozos[-1] += " " + " ".join(pal)
            else:
                trozos.append(" ".join(pal))
    return trozos


# ---------------------------------------------------------------- audio
def pcm(path):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                       capture_output=True, check=True)
    return np.frombuffer(r.stdout, dtype=np.float32)


def golpes(path):
    """Golpes de la música (onset + tempo por autocorrelación). Devuelve lista de segundos."""
    x = pcm(path)
    hop, win = 512, 2048
    n = 1 + (len(x) - win) // hop
    fr = np.lib.stride_tricks.as_strided(x, (n, win), (x.strides[0] * hop, x.strides[0]))
    S = np.abs(np.fft.rfft(fr * np.hanning(win), axis=1))
    S = np.log1p(S[:, :400])
    flux = np.maximum(np.diff(S, axis=0), 0).sum(axis=1)
    flux = (flux - flux.mean()) / (flux.std() + 1e-9)
    fps = SR / hop
    ac = np.correlate(flux, flux, "full")[len(flux) - 1:]
    lo, hi = int(fps * 60 / 180), int(fps * 60 / 70)
    lag = lo + int(np.argmax(ac[lo:hi]))
    fase = max(range(lag), key=lambda f: flux[f::lag].sum())
    return [round((f + 1) / fps, 3) for f in range(fase, len(flux), lag)], round(60 * fps / lag, 1)


def al_golpe(t, gs, tol=0.3, sesgo=-0.05):
    """El golpe más cercano a t (un poquito antes es mejor que después: el corte entra con la palabra)."""
    c = min(gs, key=lambda g: abs(g - (t + sesgo))) if gs else t
    return c if abs(c - t) <= tol else t


def dur(p):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p],
                                capture_output=True, text=True).stdout.strip())


# ---------------------------------------------------------------- letra ↔ whisper
def alinear(letra_tokens, words):
    a = [norm(t) for t in letra_tokens]
    b = [norm(w["w"]) for w in words]
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    t = [None] * len(a)
    for blk in sm.get_matching_blocks():
        for k in range(blk.size):
            t[blk.a + k] = (words[blk.b + k]["s"], words[blk.b + k]["e"])
    for op, i1, i2, j1, j2 in sm.get_opcodes():          # reemplazos 1 a 1 o parejos: también sirven
        if op == "replace" and (i2 - i1) == (j2 - j1):
            for k in range(i2 - i1):
                t[i1 + k] = (words[j1 + k]["s"], words[j1 + k]["e"])
    # lo que no se encontró, repartido entre los vecinos
    idx = [i for i, v in enumerate(t) if v]
    if not idx:
        raise SystemExit("PARADO: whisper no reconoció nada de la letra.")
    for i in range(len(t)):
        if t[i] is None:
            prev = max([j for j in idx if j < i], default=None)
            nxt = min([j for j in idx if j > i], default=None)
            if prev is None:
                t[i] = (t[nxt][0] - 0.3 * (nxt - i), t[nxt][0] - 0.3 * (nxt - i) + 0.25)
            elif nxt is None:
                t[i] = (t[prev][1] + 0.3 * (i - prev - 1), t[prev][1] + 0.3 * (i - prev))
            else:
                f = (i - prev) / (nxt - prev)
                s = t[prev][1] + f * (t[nxt][0] - t[prev][1])
                t[i] = (s, s + 0.2)
    return t


def palabras(audio, cache):
    if os.path.exists(cache):
        c = json.load(open(cache, encoding="utf-8"))
        if audio in c:
            return c[audio]
    else:
        c = {}
    sys.path.insert(0, HERE)
    import voz_a_tomas
    c[audio] = voz_a_tomas.palabras(audio)
    json.dump(c, open(cache, "w", encoding="utf-8"), ensure_ascii=False)
    return c[audio]


# ---------------------------------------------------------------- parte
def armar_parte(nombre, P, raiz, clips_dir, cache, es_hook):  # noqa: C901
    audio = os.path.join(raiz, P["audio"])
    total_audio = dur(audio)
    ws = [w for w in palabras(audio, cache) if w["s"] < P.get("hasta_letra", 1e9)]
    gs, bpm = golpes(audio)
    if P.get("sin_golpes"):            # voz en off (G14 ARG 15-12): el corte va con la palabra, no con un golpe
        gs = []
    items = P["clips"]
    tokens, dueño = [], []
    for i, it in enumerate(items):
        for tk in it["letra"].replace("|", " ").split():
            tokens.append(tk); dueño.append(i)
    tt = alinear(tokens, ws)
    ini_item = [min(tt[k][0] for k in range(len(tokens)) if dueño[k] == i) for i in range(len(items))]
    fin_letra = max(e for s, e in tt)
    # cortes al golpe (el primero, en 0)
    cortes = [0.0] + [al_golpe(ini_item[i] - 0.05, gs) for i in range(1, len(items))]
    for i in range(1, len(cortes)):                  # nunca hacia atrás
        cortes[i] = max(cortes[i], cortes[i - 1] + 0.6)
    if es_hook:
        fin = min([g for g in gs if g >= fin_letra + 0.15] or [fin_letra + 0.4])
        fin = min(fin, total_audio)
    else:
        fin = min(total_audio, fin_letra + 2.0)
        ult = items[-1]
        if "clip" in ult:              # el último clip tiene que llegar al final (hasta ×0,5); si no, la cola se acorta
            cd = dur(clip_path(clips_dir, ult["clip"]))
            fin = max(fin_letra + 0.6, min(fin, cortes[-1] + (cd - 0.05) / VEL_FINAL))
    cortes.append(fin)
    # subtítulos
    subs = []
    k0 = 0
    for i, it in enumerate(items):
        n = len(it["letra"].replace("|", " ").split())
        tks = list(range(k0, k0 + n)); k0 += n
        pos = 0
        # «|» en la letra = cortes de subtítulo puestos a mano (mandan); si no hay, cortar_por_sentido
        trozos = [x.strip() for x in it["letra"].split("|") if x.strip()] if "|" in it["letra"] else cortar_por_sentido(it["letra"])
        for trozo in trozos:
            m = len(trozo.split())
            ks = tks[pos:pos + m]; pos += m
            # Jeis 14-12: los subtítulos van sin «,» ni «.» (1.5 / 1,5 se respetan)
            limpio = re.sub(r"\s{2,}", " ", re.sub(r"(?<!\d)[.,]|[.,](?!\d)", "", trozo)).strip()
            subs.append({"text": limpio, "start": tt[ks[0]][0], "end": tt[ks[-1]][1]})
    for i in range(len(subs) - 1):
        # en la canción las pausas son música: el subtítulo se queda hasta el siguiente si la pausa es corta (< 3 s)
        hueco = subs[i + 1]["start"] - subs[i]["end"]
        subs[i]["end"] = subs[i + 1]["start"] if hueco < 3.0 else subs[i]["end"] + 0.6
        subs[i]["end"] = min(subs[i]["end"], subs[i + 1]["start"])
    subs[-1]["end"] = min(fin, subs[-1]["end"] + 0.6)
    print(f"   {nombre}: {bpm} bpm · {len(items)} clips · letra hasta {fin_letra:.2f} s · corta en {fin:.2f} s")
    return {"audio": audio, "fin": fin, "cortes": cortes, "subs": subs, "items": items, "golpes": gs}


def clip_path(clips_dir, num):
    for f in os.listdir(clips_dir):
        if re.match(rf"\s*{num}\s", f) and f.lower().endswith(".mp4"):
            return os.path.join(clips_dir, f)
    raise SystemExit(f"PARADO: no está el clip {num} en {clips_dir}")


def copiar_a_aroll(f, work):
    """El estilo del kit reconoce la pista principal por «/aroll/» en la ruta: el clip se copia ahí."""
    d = os.path.join(work, "aroll"); os.makedirs(d, exist_ok=True)
    dest = os.path.join(d, os.path.basename(f))
    if not os.path.exists(dest):
        import shutil
        shutil.copy(f, dest)
    return dest


def audio_parte(src, fin, dest, fade_in=0.0, cola=0.0, fade_out=0.0):
    """La canción de la parte, cortada en `fin` + cola con fundido de salida (y fundido de entrada si va)."""
    largo = fin + cola
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-t", f"{fin:.3f}", "-i", src, "-af", "ebur128", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", r)
    af = [f"volume={LUFS - float(m[-1]):.2f}dB"] if m else []
    if fade_in:
        af.append(f"afade=t=in:st=0:d={fade_in}")
    if fade_out:
        af.append(f"afade=t=out:st={fin - fade_out:.3f}:d={fade_out:.3f}")
    if cola:
        af.append(f"afade=t=out:st={fin - 0.15:.3f}:d={cola + 0.15:.3f}")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-t", f"{largo:.3f}"] + (["-af", ",".join(af)] if af else [])
                   + ["-ar", "48000", "-ac", "2", dest], check=True)
    return dest


def plan_timeline(name, partes, clips_dir, textos, sub_y, work, tag):
    aroll, broll, subs, sfx, txt = [], [], [], [], []
    t0 = 0.0
    for j, (pn, R, es_hook) in enumerate(partes):
        sigue = j + 1 < len(partes)
        a = audio_parte(R["audio"], R["fin"], os.path.join(work, f"{tag}_{pn}.wav"),
                        fade_in=0.08 if (j and not es_hook) else 0.0, cola=COLA if es_hook else 0.0,
                        fade_out=1.2 if not es_hook else 0.0)      # el cuerpo termina con fundido, no de golpe
        sfx.append({"file": a, "start": t0, "volume_db": 0, "full": True, "why": f"canción {pn}"})
        if es_hook and os.path.exists(SW):          # también en los hooks sueltos: el cuerpo se pega después
            sfx.append({"file": SW, "start": t0 + R["fin"] - 0.12, "volume_db": -12, "why": "unión hook-cuerpo"})
        for i, it in enumerate(R["items"]):
            a_, b_ = R["cortes"][i], R["cortes"][i + 1]
            slot = b_ - a_
            if "arriba" in it:
                for num, ty, crop in ((it["arriba"], 0.5, (0.0, 0.25, 1.0, 0.75)), (it["abajo"], -0.5, (0.0, 0.25, 1.0, 0.75))):
                    f = copiar_a_aroll(clip_path(clips_dir, num), work); cd = dur(f)
                    sp = round(max(VEL_MIN, min(1.0, (cd - 0.05) / slot)), 3)
                    seg = {"file": f, "src_in": 0.0, "start": t0 + a_, "dur": slot, "speed": sp, "scale": 1.0,
                           "anim": None, "gain_db": -100.0, "ty": ty, "crop": crop}
                    if ty > 0:
                        aroll.append(seg)
                    else:
                        broll.append(dict(seg, kind="full", scale=1.0, src_in=0.0, tapa=True))   # tapa = sin animación de entrada
                continue
            f = copiar_a_aroll(clip_path(clips_dir, it["clip"]), work); cd = dur(f)
            ultimo = (j + 1 == len(partes)) and (i + 1 == len(R["items"]))
            sp = round(max(VEL_FINAL if ultimo else VEL_MIN, min(1.0, (cd - 0.05) / slot)), 3)
            if cd < slot * sp + 0.02:
                print(f"   OJO: el clip {it['clip']} no alcanza su frase ({cd:.2f} s para {slot:.2f} s a ×{sp})")
            aroll.append({"file": f, "src_in": 0.0, "start": t0 + a_, "dur": slot, "speed": sp, "scale": 1.0,
                          "anim": None, "gain_db": -100.0})
            for tx in textos:
                if tx["clip"] == it.get("clip") and tx.get("parte", pn) == pn:
                    txt.append({"text": tx["texto"], "start": t0 + a_ + 0.15, "end": t0 + b_ - 0.1,
                                "style": tx.get("estilo", "blanco"), "y": tx.get("y", 0.6),
                                "anim": t0 + a_ > 0.5})          # Jeis: nada animado en el arranque del video
        for s in R["subs"]:
            subs.append({"text": s["text"], "start": round(t0 + s["start"], 3), "end": round(t0 + s["end"], 3),
                         "y": int(960 - sub_y * 960)})
        t0 += R["fin"]
    # las broll de la pantalla dividida no deben pisar la pista de apoyos con otra cosa (no hay más)
    return {"name": name, "fps": 30, "width": 1080, "height": 1920, "duration": round(t0, 3), "speed": 1.0,
            "aroll": aroll, "broll": broll, "subs": subs, "hook": None, "textos": txt, "pip": [], "music": None,
            "sfx": sfx, "sub_style": "tiktok", "sub_mayusculas": False, "words": [], "unused_brolls": []}


def main():
    av = sys.argv[1:]
    if len(av) < 2 or "--name" not in av:
        raise SystemExit(__doc__)
    raiz, spec = os.path.abspath(av[0]), json.load(open(av[1], encoding="utf-8"))
    name = av[av.index("--name") + 1]
    out = os.path.abspath(av[av.index("--out") + 1]) if "--out" in av else os.path.join(os.path.dirname(raiz), "EDICION CANCION")
    work = os.path.join(out, "_work"); os.makedirs(work, exist_ok=True)
    clips_dir = next(os.path.join(raiz, d) for d in os.listdir(raiz) if re.search(r"B[-_ ]?ROLL", d, re.I))
    cache = os.path.join(out, "palabras.json")
    R = {}
    for pn, P in spec["partes"].items():
        R[pn] = armar_parte(pn, P, raiz, clips_dir, cache, pn != "cuerpo")
    sub_y = spec.get("sub_y", 0.0)
    planes = {}
    hooks = [p for p in R if p != "cuerpo"]
    for k, h in enumerate(hooks):
        partes = [(h, R[h], True)] + ([("cuerpo", R["cuerpo"], False)] if k == 0 else [])
        pl = plan_timeline(name, partes, clips_dir, spec.get("textos", []), sub_y, work, h)
        mus = spec.get("musica", {}).get(h)          # voz en off: música en su propia pista, abajo de todo
        if mus:
            pl["music"] = {"file": os.path.join(raiz, mus), "volume_db": spec.get("musica_db", 0.0), "name": "música"}
        p = os.path.join(out, f"plan_{h}.json")
        json.dump(pl, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        planes[h] = p
        print(f"   plan {h}: {pl['duration']:.2f} s · {len(pl['aroll'])} clips · {len(pl['subs'])} subtítulos")
    # subtítulos: para revisar a ojo
    with open(os.path.join(out, "SUBTITULOS.txt"), "w", encoding="utf-8") as f:
        for pn in R:
            f.write(f"== {pn}\n" + "\n".join(f"{s['start']:6.2f}  {s['text']}" for s in R[pn]["subs"]) + "\n")
    # capcut_draft → hooks_en_proyecto → ascent_estilo
    cap = os.path.join(out, "capcut")
    dirs = {}
    for h, p in planes.items():
        d = os.path.join(work, f"capcut_{h}")
        shutil.rmtree(d, ignore_errors=True)        # si no, quedan timelines viejas de otra corrida
        r = subprocess.run(PY + [os.path.join(HERE, "capcut_draft.py"), "--plan", p, "--out", d, "--name", name])
        if r.returncode:
            raise SystemExit(f"PARADO: capcut_draft.py falló con {p}")
        dirs[h] = os.path.join(d, name) if os.path.isdir(os.path.join(d, name)) else d
    shutil.rmtree(cap, ignore_errors=True)
    os.makedirs(cap)
    shutil.copytree(dirs[hooks[0]], os.path.join(cap, name))
    shutil.copy(os.path.join(os.path.dirname(dirs[hooks[0]]), "root_entry.json"), cap)   # la ficha que usa el instalador
    r = subprocess.run(PY + [os.path.join(HERE, "hooks_en_proyecto.py"), os.path.join(cap, name)]
                       + [dirs[h] for h in hooks[1:]] + ["--nombres"] + [f"HOOK {h[1:]}" for h in hooks[1:]])
    if r.returncode:
        raise SystemExit("PARADO: hooks_en_proyecto.py falló")
    tl = os.path.join(cap, name, "Timelines")
    vivas = {t["id"] for t in json.load(open(os.path.join(tl, "project.json"), encoding="utf-8"))["timelines"]}
    for x in os.listdir(tl):
        if os.path.isdir(os.path.join(tl, x)) and x not in vivas:
            shutil.rmtree(os.path.join(tl, x))
    r = subprocess.run(PY + [os.path.join(AQUI, "ascent_estilo.py"), cap, "--subs", "tiktok", "--sin-zoom", "--sin-sfx", "--respetar-cortes", "--palabras", "6"])
    # --sin-sfx: en una canción un swoosh en cada corte tapa la letra; solo queda el de la unión hook → cuerpo
    if r.returncode:
        raise SystemExit("PARADO: ascent_estilo.py falló")
    print(f"\nLISTO: {os.path.join(cap, name)}\n   Subtítulos para revisar: {os.path.join(out, 'SUBTITULOS.txt')}")
    json.dump({"formato": "animacion", "cancion": True}, open(os.path.join(out, "formato.json"), "w", encoding="utf-8"))
    if "--instalar" in av:
        subprocess.run(PY + [os.path.join(HERE, "instalar_capcut_mac.py"), cap, "--sin-revision"])


if __name__ == "__main__":
    main()
