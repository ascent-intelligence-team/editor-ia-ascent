"""Censura de tabaco para Meta (regla Jeis 01-12): máscara que difumina el puro (sigue al puro cuadro a cuadro,
detectado con Grounding DINO) + pip sobre «puro/puros/picadura» en la voz. Deja el clip censurado al lado:
<carpeta>/_censurado/<clip>.mp4 (mismo largo, mismo fps) y una hoja de control con las cajas.

  python -P censurar.py <clip.mp4> [--sin-mascara] [--sin-pip] [--umbral 0.30]
"""
import json, os, subprocess, sys, wave
import numpy as np
import cv2

E = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, E)
import rutas
if rutas.HF:
    os.environ.setdefault("HF_HOME", rutas.HF)
PALABRAS_TABACO = ("puro", "puros", "picadura", "tabaco", "cigarro", "cigarros", "habano", "habanos", "nicotina",
                   "tabaquería", "tabaquerías", "tabaqueria", "tabaquerias")      # Jeis 18-12: «tabaquería» también
_modelo = None
PASO = int(os.environ.get("CENSURA_PASO", 16))     # cada cuántos cuadros detecta. 16 = rápido (Jeis se quejó de la demora); 8 = más fino


def detector():
    global _modelo
    if _modelo is None:
        import torch
        from transformers import AutoProcessor, AutoModelForZeroShotObjectDetection
        m = "IDEA-Research/grounding-dino-tiny"
        dev = "cuda" if torch.cuda.is_available() else "cpu"
        _modelo = (AutoProcessor.from_pretrained(m, size={"shortest_edge": 440, "longest_edge": 790}), AutoModelForZeroShotObjectDetection.from_pretrained(m).to(dev), dev)
    return _modelo


def detectar(frames, umbral):
    import torch
    from PIL import Image
    proc, mod, dev = detector()
    out = []
    for fr in frames:
        im = Image.fromarray(cv2.cvtColor(fr, cv2.COLOR_BGR2RGB))
        inp = proc(images=im, text="a cigar. a cardboard box.", return_tensors="pt").to(dev)
        with torch.no_grad():
            o = mod(**inp)
        r = proc.post_process_grounded_object_detection(o, inp.input_ids, threshold=umbral, text_threshold=umbral,
                                                        target_sizes=[im.size[::-1]])[0]
        H, W = fr.shape[:2]
        bs = []
        for b, s, l in zip(r["boxes"].tolist(), r["scores"].tolist(), r["text_labels"]):
            x0, y0, x1, y1 = b
            if "cigar" in l and s >= 0.34:
                if (x1 - x0) * (y1 - y0) > (0.8 if os.environ.get("CENSURA_MACRO") else 0.35) * W * H:   # gigante = el cuadro entero (en un macro, el puro ocupa casi todo)
                    continue
                bs.append((x0, y0, x1, y1, s, "puro"))
            elif "box" in l and (x1 - x0) * (y1 - y0) > 0.12 * W * H and s > 0.4:
                # caja cerca de cámara: el texto legal (franja de abajo del frente) queda ilegible
                bs.append((x0 + 0.04 * (x1 - x0), y0 + 0.62 * (y1 - y0), x1 - 0.04 * (x1 - x0), y1 - 0.02 * (y1 - y0), s, "legal"))
        out.append(bs)
    return out


def mascara_de(boxes, W, H):
    m = np.zeros((H, W), np.float32)
    for x0, y0, x1, y1, *r in boxes:
        if r and r[-1] == "legal":
            cv2.rectangle(m, (int(x0), int(y0)), (int(x1), int(y1)), 1.0, -1)
            continue
        if r and r[-1] == "zona":       # zona fija marcada a mano (puros sueltos sobre la mesa)
            cv2.rectangle(m, (int(x0), int(y0)), (int(x1), int(y1)), 1.0, -1)
            continue
        if r and r[-1] == "linea":      # puro marcado a mano: de punta a punta, con su grosor (r[0])
            cv2.line(m, (int(x0), int(y0)), (int(x1), int(y1)), 1.0, int(r[0]))
            continue
        cx, cy, w, h = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) * 1.25 + 6, (y1 - y0) * 1.25 + 6
        cv2.ellipse(m, ((cx, cy), (w * 1.1, h * 1.1), 0), 1.0, -1)
    k = int(max(9, 0.05 * max(W, H))) | 1
    return cv2.GaussianBlur(m, (k, k), 0)                # borde suave que se apaga antes del canto


def _iou(a, b):
    ix = max(0, min(a[2], b[2]) - max(a[0], b[0])); iy = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - ix * iy
    return ix * iy / u if u else 0


def persistentes(d):
    """Un puro de verdad aparece en detecciones seguidas; un dedo que se confunde, en una sola: se descarta."""
    out = []
    for i, bs in enumerate(d):
        vec = (d[i - 1] if i else []) + (d[i + 1] if i + 1 < len(d) else [])
        out.append([b for b in bs if b[-1] == "legal" or any(_iou(b, v) > 0.1 for v in vec if v[-1] == b[-1])])
    return out


def suavizar(dets, n):
    """Detección cada PASO cuadros; en el medio cada caja se interpola entre la detección de antes y la de después
    (se empareja por cercanía). Lo que aparece o desaparece se mantiene hasta la mitad del tramo."""
    ks = sorted(dets)
    res = [[] for _ in range(n)]
    for i in range(n):
        if i in dets:
            res[i] = dets[i]
            continue
        a = max([k for k in ks if k < i], default=None)
        b = min([k for k in ks if k > i], default=None)
        A, B = dets.get(a, []) if a is not None else [], dets.get(b, []) if b is not None else []
        if a is None or b is None:
            res[i] = A or B
            continue
        f = (i - a) / (b - a)
        out, usados = [], set()
        for x in A:
            cands = [(j, y) for j, y in enumerate(B) if y[-1] == x[-1] and j not in usados]
            if cands:
                j, y = min(cands, key=lambda c: abs((c[1][0] + c[1][2]) - (x[0] + x[2])) + abs((c[1][1] + c[1][3]) - (x[1] + x[3])))
                usados.add(j)
                out.append(tuple(x[k] * (1 - f) + y[k] * f for k in range(4)) + tuple(x[4:]))
            elif f < 0.5:
                out.append(x)
        out += [y for j, y in enumerate(B) if j not in usados and f >= 0.5]
        res[i] = out
    return res


def pip(src, dst_wav, palabras):
    a = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", src, "-ac", "1", "-ar", "48000", "-f", "s16le", "-"],
                       capture_output=True).stdout
    x = np.frombuffer(a, np.int16).astype(np.float32)
    sr, hechos = 48000, []
    for w in palabras:
        t = w["w"].lower().strip(".,:;¿?¡!«»\"'")
        if t in PALABRAS_TABACO:
            s0, s1 = int(max(0, w["s"] - 0.03) * sr), int(min(len(x) / sr, w["e"] + 0.03) * sr)
            seg = x[s0:s1]
            nivel = float(np.sqrt(np.mean(seg ** 2))) if len(seg) else 3000
            tt = np.arange(s1 - s0) / sr
            tono = np.sin(2 * np.pi * 1000 * tt) * min(12000, max(2500, nivel * 1.2))
            f = np.minimum(1, np.minimum(tt, tt[::-1]) / 0.006) if len(tt) else tt   # sin clic al entrar/salir
            x[s0:s1] = tono * f
            hechos.append(f"{w['w']} {w['s']:.2f}-{w['e']:.2f}")
    with wave.open(dst_wav, "wb") as wv:
        wv.setnchannels(1); wv.setsampwidth(2); wv.setframerate(sr)
        wv.writeframes(np.clip(x, -32768, 32767).astype(np.int16).tobytes())
    return hechos


def censurar(src, mascara=True, pips=True, umbral=0.30, palabras=None):
    src = src.replace("\\", "/")
    od = os.path.join(os.path.dirname(src), "_censurado")
    os.makedirs(od, exist_ok=True)
    dst = os.path.join(od, os.path.basename(src))
    # dos tandas en paralelo: la que llega segunda a un clip lo saltea (lock) y no se rehace lo ya hecho en esta corrida
    if not os.environ.get("CENSURA_FORZAR") and (os.path.exists(dst + ".lock") or
                                               (os.path.exists(dst + ".json") and os.path.getmtime(dst + ".json") > 1797450000)):
        return dst, -1, -1, ["(ya hecho o en curso)"]
    open(dst + ".lock", "w").close()
    cap = cv2.VideoCapture(src)
    fps = cap.get(cv2.CAP_PROP_FPS)
    frames = []
    while True:
        ok, fr = cap.read()
        if not ok:
            break
        frames.append(fr)
    n, (H, W) = len(frames), frames[0].shape[:2]
    cajas = [[] for _ in range(n)]
    if mascara:
        idx = sorted(set(list(range(0, n, PASO)) + [n - 1]))
        d = detectar([frames[i] for i in idx], umbral)
        d = persistentes(d)
        cajas = suavizar(dict(zip(idx, d)), n)
    tmpv = dst + ".v.mp4"
    vw = cv2.VideoWriter(tmpv, cv2.VideoWriter_fourcc(*"mp4v"), fps, (W, H))
    sig = max(6, 0.022 * max(W, H))
    for fr, bs in zip(frames, cajas):
        if bs:
            m = mascara_de(bs, W, H)[..., None]
            bl = cv2.GaussianBlur(fr, (0, 0), sig)
            fr = (fr * (1 - m) + bl * m).astype(np.uint8)
        vw.write(fr)
    vw.release()
    hechos = []
    tmpa = dst + ".a.wav"
    if pips and palabras is not None:
        hechos = pip(src, tmpa, palabras)
    else:
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", src, "-ac", "1", "-ar", "48000", tmpa], check=True)
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", tmpv, "-i", tmpa, "-map", "0:v", "-map", "1:a",
                    "-c:v", "libx264", "-crf", "15", "-preset", "medium", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                    "-shortest", dst], check=True)
    os.remove(tmpv); os.remove(tmpa)
    json.dump({"cajas": [[list(map(float, b[:4])) + [b[-1]] for b in bs] for bs in cajas], "pips": hechos},
              open(dst + ".json", "w"), indent=0)
    con = sum(1 for b in cajas if b)
    if os.path.exists(dst + ".lock"):
        os.remove(dst + ".lock")
    return dst, con, n, hechos


if __name__ == "__main__":
    a = sys.argv[1:]
    um = float(a[a.index("--umbral") + 1]) if "--umbral" in a else 0.30
    def _palabras(f):                      # palabras.json de la carpeta de trabajo: se busca subiendo desde el clip
        d = os.path.dirname(os.path.abspath(f))
        for _ in range(6):
            if os.path.exists(os.path.join(d, "palabras.json")):
                return json.load(open(os.path.join(d, "palabras.json"), encoding="utf-8"))
            d = os.path.dirname(d)
        return {}
    pal = _palabras(next((x for x in a if x.endswith(".mp4")), "."))
    for f in [x for x in a if x.endswith(".mp4")]:
        clave = next((k for k in pal if os.path.normcase(os.path.abspath(k)) == os.path.normcase(os.path.abspath(f))), None)
        r = censurar(f, "--sin-mascara" not in a, "--sin-pip" not in a, um, pal.get(clave) if clave else None)
        print(os.path.basename(f), f"máscara en {r[1]}/{r[2]} cuadros", "pips:", r[3] or "-", "" if clave else "(SIN PALABRAS)")
