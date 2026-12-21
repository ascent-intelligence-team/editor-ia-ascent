"""Pone al día el kit de edición de ESTA computadora con lo que la skill necesita. Lo corre probar.py solo; se puede repetir.

  python -P poner_al_dia.py

1. Copia al kit los scripts de Ascent que le falten (los kits instalados antes del 14-12 no traen el de volumen ni el de voz en off).
2. Si los scripts del kit apuntan a carpetas de OTRA computadora (los primeros paquetes salieron así y CapCut «no aparecía»),
   las cambia por las de esta. Las rutas que ya son de esta computadora no se tocan; antes de cambiar un archivo deja copia en _antes-editor-ia/.
No instala el kit desde cero: si no hay kit, avisa.
"""
import glob, json, os, re, shutil, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rutas

PARA_EL_KIT = ("volumen_redes.py", "voz_a_tomas.py")


def main():
    if not rutas.KIT or not os.path.isdir(rutas.K):
        print("poner al día: no hay kit de edición en esta computadora"); return 1
    hechos = []
    for f in PARA_EL_KIT:
        if not os.path.exists(f"{rutas.K}/{f}"):
            shutil.copy2(f"{rutas.KA}/{f}", f"{rutas.K}/{f}"); hechos.append("agregado " + f)
    casa = rutas.CASA
    cfg = {}
    try:
        cfg = json.load(open(rutas.KIT + "/config.json", encoding="utf-8"))
    except (OSError, ValueError):
        pass
    ag = (cfg.get("agencia") or casa + "/AGENCIA").replace("\\", "/").rstrip("/")
    kit_padre = os.path.dirname(rutas.KIT)
    reglas = [(re.compile(r"[A-Za-z]:/Users/[^/\"'\s\\]+(?=/(?:AppData|agencia-kit-edicion|\.venvs|\.claude|\.cache)\b)"), casa, casa),
              (re.compile(r"[A-Za-z]:/Herramientas/agencia-kit-edicion"), rutas.KIT, rutas.KIT),
              (re.compile(r"[A-Za-z]:/Herramientas/papelera-capcut"), casa + "/papelera-capcut", kit_padre + "/papelera-capcut"),
              (re.compile(r"[A-Za-z]:/[^\"'\n/]+/AGENCIA EDICION IA"), ag, ag)]   # (patrón, ruta de acá, la que ya es de acá)
    resp = f"{rutas.KIT}/_antes-editor-ia/{time.strftime('%Y-%m-%d_%H%M%S')}"
    n = 0
    for f in glob.glob(rutas.K + "/*.py") + glob.glob(rutas.KIT + "/presets/*.json"):
        s = open(f, encoding="utf-8", errors="surrogateescape", newline="").read()
        t = s
        for patron, nuevo, propia in reglas:
            t = patron.sub(lambda m: m.group(0) if m.group(0).lower() == propia.lower() else nuevo, t)
        if t != s:
            os.makedirs(resp, exist_ok=True); shutil.copy2(f, resp)
            open(f, "w", encoding="utf-8", errors="surrogateescape", newline="").write(t); n += 1
    if n:
        hechos.append(f"rutas de otra computadora corregidas en {n} archivos (copia en {resp})")
    print("poner al día: " + ("; ".join(hechos) if hechos else "el kit ya estaba al día"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
