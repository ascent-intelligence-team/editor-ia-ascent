"""Palabras con tiempos (whisper del kit) de los clips hablados y voces en off → palabras.json en la carpeta de trabajo.

  python -P transcribir.py "<carpeta de trabajo>" [patrón ...]      por defecto: **/1 CLIPS HABLADOS/*.mp4 y **/1 VOZ EN OFF/*
"""
import glob, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rutas
sys.path.insert(0, rutas.K)
sys.path.insert(0, rutas.KA)
from cancion_plan import palabras  # noqa: E402

E = os.path.abspath(sys.argv[1]).replace("\\", "/")
pats = sys.argv[2:] or ["**/1 CLIPS HABLADOS/*.mp4", "**/1 VOZ EN OFF/*.mp3", "**/1 VOZ EN OFF/*.wav"]
cache = E + "/palabras.json"
fs = sorted({f.replace("\\", "/") for p in pats for f in glob.glob(E + "/" + p, recursive=True) if "/_" not in f.replace("\\", "/")[len(E):]})
if not fs:
    raise SystemExit("PARADO: no encontré clips hablados ni voz en off en " + E)
for f in fs:
    w = palabras(f, cache)
    print(os.path.relpath(f, E), f"{w[0]['s']:.2f}-{w[-1]['e']:.2f}" if w else "-", " ".join(x["w"] for x in w), flush=True)
