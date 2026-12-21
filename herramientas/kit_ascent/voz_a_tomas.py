#!/usr/bin/env python3
"""ASCENT 14-12-2026 · VOZ EN OFF + clips mudos (animación) → tomas «habladas» que el kit sabe editar.

  python -P voz_a_tomas.py "<carpeta PARA EL EDITOR>" [--out "<carpeta>"]

El kit (ascent_editar.py) edita tomas donde alguien habla. En los videos de voz en off los clips son mudos y la voz
viene aparte. Esto NO edita: prepara la entrada. Necesita, dentro de la carpeta del editor:
  - una carpeta con VOZ en el nombre con h1 / h2 / h3 / cuerpo (.mp3/.wav/.m4a);
  - la carpeta de B-ROLL con los clips («01 H1 H1a.mp4», «10 cuerpo C01a.mp4»…);
  - ORDEN.txt con una línea por clip: «01 H1 H1a  →  «frase»» (la frase EXACTA que tapa ese clip).
Por cada clip corta de la voz SU frase (whisper, marcas por palabra) y le pone esa voz al clip (si la frase dura más
que el clip, se congela el último cuadro). Hook 2 = sus clips seguidos en una sola toma. Hook 3 con «(arriba)» y
«(abajo)» = pantalla dividida (arriba sobre abajo), una sola toma.
Deja «<out>/1 CLIPS HABLADOS/» (por defecto <out> = «<carpeta del editor> · TOMAS», al lado) y el comando a correr.
"""
import difflib, json, os, re, shutil, subprocess, sys, tempfile, unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
W, H, FPS = 1080, 1920, 30
AUD = (".mp3", ".wav", ".m4a", ".aac")


def norm(t):
    t = unicodedata.normalize("NFD", t.lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    return re.findall(r"[a-z0-9]+", t.replace("%", " por ciento"))


def sub(raiz, patron):
    for d in sorted(os.listdir(raiz)):
        if os.path.isdir(os.path.join(raiz, d)) and re.search(patron, d, re.I):
            return os.path.join(raiz, d)
    return None


def ff(*a):
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", *a], check=True)


def dur(p):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p],
                                capture_output=True, text=True).stdout.strip())


def palabras(audio):
    from transcribe import transcribe
    wav = os.path.join(tempfile.mkdtemp(), "v.wav")
    ff("-i", audio, "-vn", "-ac", "1", "-ar", "16000", wav)
    return transcribe(wav)["words"]


def cortes(frases, words, total):
    """[(ini, fin)] de cada frase dentro de la voz: alinea las palabras del guion con las de whisper."""
    g, gi = [], []                                  # tokens del guion y a qué frase pertenecen
    for i, f in enumerate(frases):
        for t in norm(f):
            g.append(t); gi.append(i)
    w, wi = [], []                                  # tokens de whisper y a qué palabra pertenecen
    for j, x in enumerate(words):
        for t in norm(x["w"]):
            w.append(t); wi.append(j)
    m = difflib.SequenceMatcher(None, g, w, autojunk=False)
    pal = {}                                         # frase → índices de palabras de whisper que le tocan
    for a, b, n in m.get_matching_blocks():
        for k in range(n):
            pal.setdefault(gi[a + k], []).append(wi[b + k])
    ini, fin = [], []
    for i in range(len(frases)):
        js = pal.get(i)
        if not js:
            raise SystemExit(f"PARADO: no encontré en la voz la frase «{frases[i]}». ¿La voz dice el guion tal cual?")
        ini.append(words[min(js)]["s"]); fin.append(words[max(js)]["e"])
    out = []
    for i in range(len(frases)):
        a = 0.0 if i == 0 else (fin[i - 1] + ini[i]) / 2
        b = total if i == len(frases) - 1 else (fin[i] + ini[i + 1]) / 2
        out.append((round(a, 3), round(b, 3)))
    return out


def toma(video, audio, a, b, dest, vf=None):
    """El clip con el tramo [a, b] de la voz; si la voz es más larga, se congela el último cuadro."""
    d = b - a
    v = vf or f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}"
    ff("-i", video, "-ss", str(a), "-t", str(d), "-i", audio,
       "-filter_complex", f"[0:v]{v},fps={FPS},tpad=stop_mode=clone:stop_duration={d + 1:.2f},trim=duration={d:.3f},setpts=PTS-STARTPTS[v]",
       "-map", "[v]", "-map", "1:a", "-c:v", "libx264", "-crf", "16", "-preset", "fast", "-pix_fmt", "yuv420p",
       "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-t", f"{d:.3f}", dest)


def main():
    av = sys.argv[1:]
    if not av or av[0].startswith("--"):
        raise SystemExit(__doc__)
    raiz = os.path.abspath(av[0])
    out = os.path.abspath(av[av.index("--out") + 1]) if "--out" in av else raiz.rstrip("\\/") + " · TOMAS"
    dv, db = sub(raiz, r"VOZ"), sub(raiz, r"B[-_ ]?ROLL|UGC|APOYO")
    orden = os.path.abspath(av[av.index("--orden") + 1]) if "--orden" in av else os.path.join(raiz, "ORDEN.txt")
    if not dv or not db or not os.path.exists(orden):
        raise SystemExit("PARADO: hace falta la carpeta de VOZ, la de B-ROLL y ORDEN.txt (ver la ayuda de arriba).")
    voces = {}
    for f in os.listdir(dv):
        if f.lower().endswith(AUD):
            n = os.path.splitext(f)[0].lower()
            k = "cuerpo" if "cuerpo" in n else (f"h{m.group(1)}" if (m := re.search(r"h(?:ook)?\s*([1-3])", n)) else None)
            if k:
                voces[k] = os.path.join(dv, f)
    clips = {re.match(r"\s*(\d+)", f).group(1): os.path.join(db, f) for f in os.listdir(db)
             if f.lower().endswith(".mp4") and re.match(r"\s*\d+", f)}
    filas = []                                       # (nº, sección, archivo, frase)
    for l in open(orden, encoding="utf-8"):
        m = re.match(r"\s*(\d+)\s+(.*?)\s*(?:→|->)\s*«?(.*?)»?\s*$", l)
        if not m:
            continue
        num, nom, frase = m.groups()
        frase = re.sub(r"^\(hook\s*\d[^)]*\)\s*", "", frase).strip()
        frase = re.sub(r"^\d+(?:-\d+)?\s+", "", frase).strip()      # G24: «04-05 Una noche…» = nº de frase del guion
        hk = re.search(r"\bH([1-3])\b", nom)
        sec = f"h{hk.group(1)}" if hk else "cuerpo"
        if num not in clips:
            raise SystemExit(f"PARADO: ORDEN.txt nombra el clip {num} ({nom}) y no está en {db}.")
        filas.append((num, sec, clips[num], frase, nom))
    falta = {s for _, s, *_ in filas} - set(voces)
    if falta:
        raise SystemExit(f"PARADO: falta la voz de {', '.join(sorted(falta))} en {dv}.")

    dest = os.path.join(out, "1 CLIPS HABLADOS")
    shutil.rmtree(dest, ignore_errors=True)
    os.makedirs(dest)
    tmp = tempfile.mkdtemp()
    n, log, tj = 0, [], {}   # tj → tomas.json (lo usa separar_voz.py)
    for sec in ("h1", "cuerpo", "h2", "h3"):
        fs = [f for f in filas if f[1] == sec]
        if not fs:
            continue
        voz = voces[sec]
        total = dur(voz)
        words = palabras(voz)
        arriba = [f for f in fs if "arriba" in f[4].lower()]
        abajo = [f for f in fs if "abajo" in f[4].lower()]
        dividida = sec not in ("h1", "cuerpo") and arriba and abajo
        if dividida:
            fs = abajo                                # la frase de arriba es la misma que la de abajo
        cs = cortes([f[3] for f in fs], words, total)
        etiqueta = {"h1": "H1", "cuerpo": "cuerpo", "h2": "H2", "h3": "H3"}[sec]
        if sec in ("h1", "cuerpo"):
            for (num, _, clip, frase, nom), (a, b) in zip(fs, cs):
                n += 1
                nombre = f"{n:02d} {etiqueta} {num}.mp4"
                toma(clip, voz, a, b, os.path.join(dest, nombre))
                log.append(f"{nombre} ← {os.path.basename(clip)} · {a:.2f}-{b:.2f} s · «{frase}»")
                tj[nombre] = {"voz": voz, "voz_desde": a, "partes": [{"clip": clip, "desde": 0.0, "hasta": round(b - a, 3)}]}
        else:
            n += 1
            nombre = f"{n:02d} {etiqueta}.mp4"
            if dividida:                             # pantalla dividida: arriba UN clip; abajo sus clips seguidos, cada uno con su frase
                a_ = arriba[0][2]
                partes, abj = [], []
                for i, ((num, _, clip, frase, nom), (a, b)) in enumerate(zip(fs, cs)):
                    p = os.path.join(tmp, f"{sec}_abajo_{i}.mp4")
                    toma(clip, voz, a, b, p)
                    partes.append(p)
                    off = abj[-1]["hasta"] if abj else 0.0
                    abj.append({"clip": clip, "desde": off, "hasta": round(off + b - a, 3)})
                lista = os.path.join(tmp, f"{sec}_abajo.txt")
                open(lista, "w", encoding="utf-8").write("".join(f"file '{p.replace(os.sep, '/')}'\n" for p in partes))
                bott = os.path.join(tmp, f"{sec}_abajo.mp4")
                ff("-f", "concat", "-safe", "0", "-i", lista, "-c", "copy", bott)
                d = dur(bott)
                ff("-i", a_, "-i", bott, "-filter_complex",
                   f"[0:v]scale={W}:-2,crop={W}:{H // 2},fps={FPS},tpad=stop_mode=clone:stop_duration={d + 1:.2f}[t];"
                   f"[1:v]scale={W}:-2,crop={W}:{H // 2},fps={FPS},tpad=stop_mode=clone:stop_duration={d + 1:.2f}[u];"
                   f"[t][u]vstack,trim=duration={d:.3f},setpts=PTS-STARTPTS[v]",
                   "-map", "[v]", "-map", "1:a", "-c:v", "libx264", "-crf", "16", "-preset", "fast", "-pix_fmt", "yuv420p",
                   "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-t", f"{d:.3f}", os.path.join(dest, nombre))
                log.append(f"{nombre} ← pantalla dividida: {os.path.basename(a_)} arriba / "
                           + " + ".join(os.path.basename(x["clip"]) for x in abj) + " abajo · "
                           + " · ".join(f"«{f[3]}» {a:.2f}-{b:.2f}" for f, (a, b) in zip(fs, cs)))
                tj[nombre] = {"voz": voz, "voz_desde": cs[0][0], "partes": [], "dividida": [a_, abj]}
            else:                                    # sus clips seguidos, cada uno con su frase
                partes = []
                for i, ((num, _, clip, frase, nom), (a, b)) in enumerate(zip(fs, cs)):
                    p = os.path.join(tmp, f"{sec}_{i}.mp4")
                    toma(clip, voz, a, b, p)
                    partes.append(p)
                    log.append(f"{nombre} (parte {i + 1}) ← {os.path.basename(clip)} · {a:.2f}-{b:.2f} s · «{frase}»")
                    t = tj.setdefault(nombre, {"voz": voz, "voz_desde": cs[0][0], "partes": []})
                    off = t["partes"][-1]["hasta"] if t["partes"] else 0.0
                    t["partes"].append({"clip": clip, "desde": off, "hasta": round(off + b - a, 3)})
                lista = os.path.join(tmp, f"{sec}.txt")
                open(lista, "w", encoding="utf-8").write("".join(f"file '{p.replace(os.sep, '/')}'\n" for p in partes))
                ff("-f", "concat", "-safe", "0", "-i", lista, "-c", "copy", os.path.join(dest, nombre))
        print(f"   {etiqueta}: {len(fs)} clips con su frase", flush=True)
    open(os.path.join(out, "TOMAS.txt"), "w", encoding="utf-8").write("\n".join(log) + "\n")
    json.dump(tj, open(os.path.join(out, "tomas.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("\n".join(log))
    print(f"\nListo: {n} tomas en {dest}\nAhora: ascent_editar.py \"{out}\" --name \"<MARCA Gx dd-mm>\" --subs tiktok"
          f"\n(sin --instalar) y después: separar_voz.py \"<EDICION/capcut/<nombre>>\" \"{out}\" [--musica <mp3>] e instalar_capcut_mac.py")


if __name__ == "__main__":
    main()
