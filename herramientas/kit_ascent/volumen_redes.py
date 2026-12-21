#!/usr/bin/env python3
"""Volumen para redes (Jeis 13-12-2026): todo video exportado se entrega a -14 LUFS, pico -1 dB.

  python -P volumen_redes.py "<carpeta con los MP4 exportados o un .mp4>" [--abrir]

CapCut exporta bajito (~-23 LUFS) y en el teléfono no se escucha. Esto mide cada MP4 (dos pasadas de loudnorm),
sube todo el audio parejo (la mezcla voz/música queda igual) y deja la copia en «<carpeta>/VOLUMEN OK/».
La imagen se copia tal cual (no se recomprime). Los originales no se tocan.
"""
import json, os, re, subprocess, sys

OBJ = "I=-14:TP=-1:LRA=11"


def medir(f, filtro):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", f, "-af", filtro, "-f", "null", "-"],
                       capture_output=True, text=True, errors="replace")
    return r.stderr


def nivel(f):
    e = medir(f, "ebur128=peak=true")
    i = re.findall(r"I:\s+(-?[\d.]+) LUFS", e)
    p = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", e)
    return (float(i[-1]) if i else None), (float(p[-1]) if p else None)


def normalizar(f, out):
    e = medir(f, f"loudnorm={OBJ}:print_format=json")
    j = json.loads(e[e.rindex("{"):e.rindex("}") + 1])
    af = (f"loudnorm={OBJ}:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}"
          f":measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true,aresample=48000")
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", f, "-map", "0", "-c:v", "copy",
                    "-af", af, "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out], check=True)


def main():
    av = sys.argv[1:]
    rutas = [a for a in av if not a.startswith("--")]
    if not rutas:
        sys.exit(__doc__)
    src = rutas[0]
    if os.path.isdir(src):
        carpeta = src
        vids = sorted(os.path.join(src, x) for x in os.listdir(src) if x.lower().endswith(".mp4"))
    else:
        carpeta, vids = os.path.dirname(src), [src]
    if not vids:
        sys.exit("No hay MP4 en " + src)
    dest = os.path.join(carpeta, "VOLUMEN OK")
    os.makedirs(dest, exist_ok=True)
    mal = 0
    for f in vids:
        antes = nivel(f)
        out = os.path.join(dest, os.path.basename(f))
        normalizar(f, out)
        i, p = nivel(out)
        ok = i is not None and abs(i + 14) <= 0.5 and p is not None and p <= 0
        mal += not ok
        print(f"{'OK ' if ok else 'MAL'} {os.path.basename(f)}: {antes[0]} LUFS -> {i} LUFS · pico {p} dB")
    print(f"Listo en: {dest}" + ("" if not mal else f"  ({mal} para revisar)"))
    if "--abrir" in av and os.name == "nt":
        subprocess.run(["explorer.exe", os.path.normpath(dest)])
    sys.exit(1 if mal else 0)


if __name__ == "__main__":
    main()
