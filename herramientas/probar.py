"""Autochequeo: ¿esta computadora puede editar con la skill? No toca ningún proyecto. Sale con 1 si falta algo obligatorio.

  python -P probar.py
"""
import importlib.util, os, shutil, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rutas

mal = []


def linea(ok, que, arreglo="", obligatorio=True):
    print(("OK    " if ok else ("FALTA " if obligatorio else "AVISO ")) + que + ("" if ok or not arreglo else "  →  " + arreglo))
    if not ok and obligatorio:
        mal.append(que)


try:                                          # la skill se actualiza sola: el gancho queda puesto en Claude Code
    import gancho
    linea(gancho.instalar() == 0, "actualización automática (gancho de Claude Code)", "no pude escribir settings.json de Claude Code; se actualiza a mano con git pull", False)
except Exception as e:                        # noqa: BLE001
    linea(False, "actualización automática: " + str(e)[:120], "", False)
linea(bool(rutas.KIT), "kit de edición de Ascent (agencia-kit-edicion)",
      "instalar primero el paquete «SKILL EDICION ASCENT» que manda Jeis; si está en otra carpeta, ponerla en local/rutas.json")
if rutas.KIT:
    import poner_al_dia                      # agrega al kit lo que le falte y corrige rutas de otra computadora
    poner_al_dia.main()
    for s in ("capcut_draft.py", "hooks_en_proyecto.py", "instalar_capcut_mac.py", "volumen_redes.py", "voz_a_tomas.py", "transcribe.py", "matting.py"):
        linea(os.path.exists(f"{rutas.K}/{s}"), "kit · " + s, "el kit está incompleto: correr python -P herramientas/poner_al_dia.py; si sigue faltando, avisarle a Jeis")
    linea(os.path.exists(rutas.KIT + "/presets/ascent-presets.json"), "kit · presets de Ascent", "falta la capa Ascent del paquete")
    for f in ("TikTokSans-ExtraBold.ttf", "TikTokSans-SemiBold.ttf", "InterDisplay-Bold.ttf", "Poppins-Bold.ttf"):
        try:
            rutas.fuente(f); ok = True
        except SystemExit:
            ok = False
        linea(ok, "fuente " + f, "está en fuentes-ascent del kit: doble clic → Instalar")
    linea(bool(rutas.RISER and os.path.exists(rutas.RISER)), "sonido riser del arranque", "viene en sfx-ascent del kit; sin él no se pone el riser", False)
linea(bool(rutas.CAPCUT), "carpeta de proyectos de CapCut", "instalar CapCut de escritorio y abrirlo una vez")
for exe in ("ffmpeg", "ffprobe"):
    linea(bool(shutil.which(exe)), exe, "instalar ffmpeg y reabrir Claude")
for mod, nombre, obl in (("PIL", "pillow", True), ("numpy", "numpy", True), ("cv2", "opencv-python (solo censura)", False),
                         ("torch", "torch (solo máscara de censura)", False), ("transformers", "transformers (solo máscara de censura)", False)):
    r = subprocess.run([rutas.PYEXE, "-c", f"import {mod}"], capture_output=True)
    linea(r.returncode == 0, "python · " + nombre, f'"{rutas.PYEXE}" -m pip install {nombre.split()[0]}', obl)
linea(bool(rutas.EMO), "carpeta de emojis de iPhone (PNG)",
      "no es obligatoria: se usan los de la carpeta «EMOJIS IPHONE» de cada paquete; si tenés una general, ponela en local/rutas.json", False)
linea(bool(rutas.MUS), "biblioteca de música", "no es obligatoria: se usa la música que viene en cada paquete", False)

if not mal:                                   # prueba real: un cartel y el estilo cargan
    try:
        from carteles import cartel
        d = tempfile.mkdtemp()
        cartel("Prueba", d + "/c.png", "tiktok")
        r = subprocess.run([rutas.PYEXE, "-P", "-c", "import sys; sys.path.insert(0, sys.argv[1]); import ascent_estilo, cancion_plan", rutas.KA],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        linea(os.path.exists(d + "/c.png"), "prueba · hacer un cartel")
        linea(r.returncode == 0, "prueba · estilo y alineador de la skill cargan con este kit", (r.stderr or "").strip()[-200:])
        shutil.rmtree(d, ignore_errors=True)
    except BaseException as e:               # noqa: BLE001
        linea(False, "prueba · " + str(e)[:160])
print("\nLISTO PARA EDITAR" if not mal else f"\nNO ESTÁ LISTA: falta {len(mal)} cosa(s) obligatoria(s). Arreglar eso antes de editar.")
sys.exit(1 if mal else 0)
