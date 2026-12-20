"""Base de los armadores: niveles de audio, tramos con voz, subtítulos con tiempos reales, fila de clips hablados, música y textos.
Se carga con exec desde el armador (ver ejemplos/): usa su carpeta E y su palabras.json."""
import json, os, re, shutil, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, globals().get("HERR") or os.environ.get("EDITOR_IA_HERR") or os.path.dirname(os.path.abspath(__file__)))
import rutas
K = rutas.K
sys.path.insert(0, K)
sys.path.insert(0, rutas.KA)
from cancion_plan import alinear, cortar_por_sentido, dur  # noqa: E402

E = globals().get("E") or os.getcwd().replace("\\", "/")     # la carpeta de trabajo: la define el armador antes del exec
PY = [rutas.PYEXE, "-P"]
PAL = json.load(open(E + "/palabras.json", encoding="utf-8")) if os.path.exists(E + "/palabras.json") else {}
MUS = (rutas.MUS or "") + "/"
EMO = rutas.EMO
FONT_B = rutas.fuente("TikTokSans-ExtraBold.ttf")
FONT_M = rutas.fuente("TikTokSans-SemiBold.ttf")
W, H = 1080, 1920


# ------------------------------------------------------------------ audio
def lufs(f):
    r = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-nostats", "-i", f, "-af", "ebur128", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", r)
    return float(m[-1]) if m else -23.0


def rms_db(f, hop=0.02):
    x = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", f, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                       capture_output=True).stdout
    a = np.frombuffer(x, np.int16).astype(np.float32) / 32768
    n = int(16000 * hop)
    k = len(a) // n
    return 20 * np.log10(np.sqrt((a[:k * n].reshape(k, n) ** 2).mean(1)) + 1e-9), hop


def tramos(f, gap=0.28, pre=0.06, post=0.14):
    """Tramos con voz del clip (energía), dentro de lo que whisper oyó. Silencios > gap se cortan."""
    w = PAL[f]
    lo, hi = max(0.0, w[0]["s"] - 0.25), w[-1]["e"] + 0.35
    db, hop = rms_db(f)
    thr = max(db.max() - 32, -45)
    on = [i * hop for i, v in enumerate(db) if v > thr and lo <= i * hop <= hi]
    if not on:
        return [(lo, hi)]
    tr = [[on[0], on[0] + hop]]
    for t in on[1:]:
        if t - tr[-1][1] > gap:
            tr.append([t, t + hop])
        else:
            tr[-1][1] = t + hop
    d = dur(f)
    return [(max(0.0, a - pre), min(d, b + post)) for a, b in tr if b - a > 0.08]


# ------------------------------------------------------------------ subtítulos: texto del guion con tiempos reales
def subs_de(texto, words, a_linea, maxp):
    """texto = guion de esa toma; words = whisper de la toma; a_linea(t) = segundo en la línea de tiempo (o None)."""
    trozos = [c.strip() for c in texto.split("|")] if "|" in texto else cortar_por_sentido(texto, maxp=maxp, minp=2)
    toks = " ".join(trozos).split()
    t = alinear(toks, words)
    out, k = [], 0
    for tr in trozos:
        n = len(tr.split())
        s, e = a_linea(t[k][0]), a_linea(t[k + n - 1][1])
        k += n
        if s is None or e is None:
            continue
        txt = re.sub(r"[.,;:]+(?=\s|$)", "", tr).strip()      # sin «,» ni «.» (regla de la casa)
        out.append({"text": txt, "start": round(s, 3), "end": round(max(e, s + 0.4), 3)})
    for a, b in zip(out, out[1:]):
        a["end"] = min(a["end"], b["start"])
    return out


def hablados(spec):
    """Pone los clips hablados en fila sin silencios. Devuelve aroll, subs, y los límites (inicio, fin) de cada clip."""
    aroll, subs, lim = [], [], {}
    t0 = spec.get("t0", 0.0)
    for num, texto in spec["clips"]:
        f = spec["dir"] + "/" + num + ".mp4"
        trs = tramos(f)
        ini = t0
        mapa = []
        for a, b in trs:
            aroll.append({"file": f, "src_in": round(a, 3), "start": round(t0, 3), "dur": round(b - a, 3), "speed": 1.0,
                          "scale": 1.0, "anim": None, "gain_db": 0.0, "src_out": round(b, 3)})
            mapa.append((a, b, t0))
            t0 += b - a

        def a_linea(t, mapa=mapa):
            for a, b, s in mapa:
                if a - 0.05 <= t <= b + 0.05:
                    return s + min(max(t - a, 0), b - a)
            prox = min(mapa, key=lambda m: min(abs(t - m[0]), abs(t - m[1])))
            return prox[2] + (0 if t < prox[0] else prox[1] - prox[0])
        if spec.get("subs"):
            subs += subs_de(texto, PAL[f], a_linea, spec.get("maxp", 6))
        lim[num] = (ini, t0)
    return aroll, subs, lim, t0


def musica(file, voz_lufs, bajo=13.0):
    return {"file": file, "volume_db": round((voz_lufs - bajo) - lufs(file), 1), "name": "música"}
def texto(text, start, end, style="blanco", y=0.76, scale=0.6, x=0.0, anim=True):
    return {"text": text, "start": round(start, 3), "end": round(end, 3), "style": style, "y": y, "scale": scale,
            "x": x, "anim": anim and start > 0.3}

