"""Separa la censura en dos piezas para poder elegir en CapCut dónde va el difuminado (Jeis 16-12, G53):
  <carpeta>/_pip/<clip>.mp4      → video ORIGINAL (sin difuminar) + audio con el pip
  <carpeta>/_mascara/<clip>.mov  → solo el difuminado del puro, con transparencia (ProRes 4444), va en una capa encima
Usa las cajas ya medidas en _censurado/<clip>.mp4.json (no vuelve a detectar).

  python -P capa_mascara.py <clip.mp4> [...]
"""
import json, os, subprocess, sys
import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from censurar import mascara_de  # noqa: E402


def separar(src):
    src = src.replace("\\", "/")
    d, n = os.path.dirname(src), os.path.basename(src)
    cen = f"{d}/_censurado/{n}"
    cajas = json.load(open(cen + ".json"))["cajas"]
    os.makedirs(f"{d}/_pip", exist_ok=True)
    os.makedirs(f"{d}/_mascara", exist_ok=True)
    pipf = f"{d}/_pip/{n}"
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", src, "-i", cen, "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "copy", "-shortest", pipf], check=True)
    cap = cv2.VideoCapture(src)
    fps = cap.get(cv2.CAP_PROP_FPS)
    W, H = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    movf = f"{d}/_mascara/{os.path.splitext(n)[0]}.mov"
    ff = subprocess.Popen(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}",
                           "-r", f"{fps}", "-i", "-", "-c:v", "prores_ks", "-profile:v", "4444", "-pix_fmt", "yuva444p10le",
                           movf], stdin=subprocess.PIPE)
    sig = max(6, 0.022 * max(W, H))
    i = con = 0
    while True:
        ok, fr = cap.read()
        if not ok:
            break
        bs = [tuple(b) for b in (cajas[i] if i < len(cajas) else [])]
        out = np.zeros((H, W, 4), np.uint8)
        if bs:
            m = mascara_de(bs, W, H)
            out[..., :3] = cv2.GaussianBlur(fr, (0, 0), sig)
            out[..., 3] = (m * 255).astype(np.uint8)
            con += 1
        ff.stdin.write(out.tobytes())
        i += 1
    ff.stdin.close()
    ff.wait()
    return pipf, movf, con, i


if __name__ == "__main__":
    for f in sys.argv[1:]:
        p, m, c, n = separar(f)
        print(os.path.basename(f), f"capa con difuminado en {c}/{n} cuadros")
