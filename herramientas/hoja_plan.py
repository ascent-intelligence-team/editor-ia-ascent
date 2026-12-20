"""Hoja de control de un plan (aproximada, NO es el render de CapCut): un cuadro cada `paso` s con el clip que toca,
los b-roll/gráficos encima, los textos (cajas) y el subtítulo. Sirve para ver orden, tiempos y que nada tape la cara.

  python -P hoja_plan.py EDICION/G41/plan.json salida.jpg [paso]
"""
import json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rutas
from PIL import Image, ImageDraw, ImageFont

plan = json.load(open(sys.argv[1], encoding="utf-8"))
out, paso = sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 1.0
W, H, w, h = 1080, 1920, 270, 480
F = ImageFont.truetype(rutas.fuente("TikTokSans-ExtraBold.ttf"), 40)


def cuadro(f, t):
    if f.lower().endswith((".png", ".jpg")):
        return Image.open(f).convert("RGBA")
    x = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-ss", f"{max(0, t):.3f}", "-i", f, "-frames:v", "1",
                        "-f", "image2pipe", "-vcodec", "png", "-pix_fmt", "rgba", "-"], capture_output=True).stdout
    import io
    return Image.open(io.BytesIO(x)).convert("RGBA") if x else None


def recorte(im, c):
    if c and len(c) == 4:
        return im.crop((int(c[0] * im.width), int(c[1] * im.height), int(c[2] * im.width), int(c[3] * im.height)))
    return im


def sin_fondo(im):
    import numpy as np, cv2
    sys.path.insert(0, rutas.K)
    from matting import person_prob
    a = np.array(im.convert("RGB"))[..., ::-1].copy()
    pr = person_prob(a)
    m = cv2.resize(pr.astype(np.float32), (im.width, im.height))
    x = np.array(im); x[..., 3] = (np.clip((m - 0.3) / 0.4, 0, 1) * 255).astype(np.uint8)
    return Image.fromarray(x)


def pegar(can, im, scale, tx, ty):
    fit = min(W / im.width, H / im.height) * scale
    im = im.resize((max(1, int(im.width * fit)), max(1, int(im.height * fit))))
    can.alpha_composite(im, (int(W / 2 + tx * W / 2 - im.width / 2), int(H / 2 - ty * H / 2 - im.height / 2)))


def caja(can, txt, y, scale, x, style):
    d = ImageDraw.Draw(can)
    f = ImageFont.truetype(F.path, int(70 * scale / 0.6))
    bb = d.textbbox((0, 0), txt, font=f)
    cx, cy = W / 2 + x * W / 2, H / 2 - y * H / 2
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    if style != "normal":
        d.rounded_rectangle([cx - tw / 2 - 20, cy - th / 2 - 16, cx + tw / 2 + 20, cy + th / 2 + 16], 14,
                            fill="#e62a2a" if style == "rojo" else "white")
    d.text((cx - tw / 2, cy - th / 2 - bb[1]), txt, font=f, fill="black" if style == "blanco" else "white",
           stroke_width=3 if style == "normal" else 0, stroke_fill="black")


MOV = True
n = int(plan["duration"] / paso) + 1
tiles = []
for i in range(n):
    t = i * paso + 0.05
    can = Image.new("RGBA", (W, H), "black")
    for a in plan["aroll"]:
        if a["start"] <= t < a["start"] + a["dur"]:
            im = cuadro(a["file"], a["src_in"] + (t - a["start"]) * a.get("speed", 1))
            if im:
                pegar(can, recorte(im, a.get("crop")), a.get("scale", 1.0), a.get("tx", 0), a.get("ty", 0))
    for b in sorted(plan["broll"], key=lambda b: b["start"]):
        if b["start"] <= t < b["start"] + b["dur"] and (MOV or not b["file"].endswith(".mov")):
            im = cuadro(b["file"], b.get("src_in", 0) + (t - b["start"]))
            if im:
                sc = b.get("scale", 1.0)
                if b.get("crop"):
                    im = recorte(im, b["crop"])
                elif b["file"].endswith(".mp4") or b["file"].endswith(".mov") and im.height > 300:
                    sc = max(W / im.width, H / im.height) / min(W / im.width, H / im.height) * (b.get("scale") or 1)
                pegar(can, im, sc, b.get("tx", 0), b.get("ty", 0))
    for q in plan.get("pip", []):
        if q["start"] <= t < q["start"] + q["dur"]:
            im = cuadro(q["file"], q["src_in"] + (t - q["start"]))
            if im:
                pegar(can, sin_fondo(im) if q.get("cutout") else im, q.get("scale", 0.457), q.get("x", 0), q.get("y", -0.488))
    for x in plan["textos"]:
        if x["start"] <= t < x["end"]:
            caja(can, x["text"], x["y"], x["scale"], x.get("x", 0), x["style"])
    for s in plan["subs"]:
        if s["start"] <= t < s["end"]:
            caja(can, s["text"], float(sys.argv[4]) if len(sys.argv) > 4 else -0.32, 0.45, 0, "normal")
    d = ImageDraw.Draw(can)
    d.rectangle([0, 0, 250, 70], fill="black")
    d.text((10, 8), f"{t:.1f}s", font=F, fill="yellow")
    tiles.append(can.convert("RGB").resize((w, h)))
cols = 8
sheet = Image.new("RGB", (cols * w, ((len(tiles) + cols - 1) // cols) * h))
for i, im in enumerate(tiles):
    sheet.paste(im, ((i % cols) * w, (i // cols) * h))
sheet.save(out, quality=82)
print(out, len(tiles))
