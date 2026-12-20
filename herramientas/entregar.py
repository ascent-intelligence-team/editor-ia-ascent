"""Después de que Jeis exporta: volumen a -14 LUFS (queda en «VOLUMEN OK») y nombre con el código del guion.
Sin el código, la plataforma no reconoce el archivo.

  python -P entregar.py "<carpeta EXPORTS>" G93=XX_S51_CBO6_G13_H1 G95=XX_S51_CBO6_G15_H1 [--abrir]
"""
import os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rutas

a = sys.argv[1:]
carpeta = a[0]
nombres = dict(x.split("=", 1) for x in a[1:] if "=" in x)
r = subprocess.run([rutas.PYEXE, "-P", rutas.K + "/volumen_redes.py", carpeta] + (["--abrir"] if "--abrir" in a else []))
if r.returncode:
    raise SystemExit("PARADO: volumen_redes falló")
ok = os.path.join(carpeta, "VOLUMEN OK")
for viejo, nuevo in nombres.items():
    src = next((f for f in os.listdir(ok) if os.path.splitext(f)[0].lower() == viejo.lower()), None)
    if not src:
        print(f"OJO: no hay «{viejo}» en VOLUMEN OK"); continue
    dst = os.path.join(ok, nuevo + os.path.splitext(src)[1])
    if os.path.exists(dst):
        print(f"OJO: ya existe {os.path.basename(dst)}; no lo piso"); continue
    os.rename(os.path.join(ok, src), dst)
    print(f"{src} → {os.path.basename(dst)}")
print("En VOLUMEN OK:", sorted(os.listdir(ok)))
