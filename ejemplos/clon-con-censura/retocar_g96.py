"""EJEMPLO REAL de retoque en el lugar (proyecto que la persona ya editó). Lo común ya está en proyecto.py.
Jeis 18-12, G96: (1) la palabra roja se veía como mancha: brillo más chico y sin borde; (2) los carteles
(«No es tu culpa», «Hoja Entera», el del cierre) en Inter Display, blancos, sin el borde negro, con sombra suave.
Se toca SU proyecto en el lugar, con respaldo antes. CapCut CERRADO."""
import glob, json, os, shutil, subprocess, time
E = os.getcwd().replace("\\", "/")
AQUI = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/")
HERR = os.environ.get("EDITOR_IA_HERR") or os.path.expanduser("~/.claude/skills/editor-ia-ascent/herramientas").replace("\\", "/")
sys.path.insert(0, HERR)
import rutas
PROY = rutas.proyecto("MarcaB G96 19-12")
INTER = rutas.fuente("InterDisplay-Bold.ttf")
CARTELES = ("No es tu culpa", "Hoja Entera", "Hoja entera · Torcido a mano")
SOMBRA = {"thickness_projection_angle": -45, "thickness_projection_enable": False, "diffuse": 0.031, "alpha": 0.42,
          "distance": 0, "angle": 0, "thickness_projection_distance": 0,
          "content": {"render_type": "solid", "solid": {"color": [0, 0, 0]}}}
if b"capcut" in subprocess.run("tasklist" if os.name == "nt" else ["ps", "-A"], capture_output=True).stdout.lower():
    raise SystemExit("PARADO: CapCut está abierto (cerralo del todo)")
bk = f"{E}/_respaldo-G96-jeis-{time.strftime('%H%M')}"
shutil.copytree(PROY, bk)
print("respaldo:", bk, "· fuente", INTER)
for f in [PROY + "/draft_content.json"] + glob.glob(PROY + "/Timelines/*/draft_content.json"):
    d = json.load(open(f, encoding="utf-8"))
    ns = nc = 0
    for m in d["materials"]["texts"]:
        c = json.loads(m["content"])
        if m.get("type") == "subtitle":
            for st in c["styles"]:
                st.pop("strokes", None)
                st["shadows"] = [dict(SOMBRA, diffuse=0.06, alpha=0.75, content={"render_type": "solid", "solid": {"color": [1.0, 0.12, 0.12]}})]
            m.update(border_width=0.0, border_color="", has_shadow=True, shadow_alpha=0.75, shadow_smoothing=0.35, shadow_color="#FF1F1F")
            ns += 1
        elif c["text"] in CARTELES:
            for st in c["styles"]:
                st.pop("strokes", None)
                st["font"] = {"id": "", "path": INTER}
                st["shadows"] = [SOMBRA]
            m.update(font_path=INTER, border_width=0.0, border_color="", has_shadow=True, shadow_alpha=0.42,
                     shadow_color="#000000", shadow_smoothing=0.56, shadow_distance=0.0)
            nc += 1
        m["content"] = json.dumps(c, ensure_ascii=False)
    json.dump(d, open(f, "w", encoding="utf-8"), ensure_ascii=False)
    print(os.path.basename(os.path.dirname(f)), "· palabras rojas", ns, "· carteles", nc)
