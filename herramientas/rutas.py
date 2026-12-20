"""Dónde está cada cosa en ESTA máquina. Nada de rutas fijas en los scripts: todo sale de acá.
Orden: variable de entorno → local/rutas.json (no se sube a GitHub) → lugares de siempre.

  python -P rutas.py        muestra lo que encontró y lo que falta
"""
import json, os, sys

AQUI = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/")
SKILL = os.path.dirname(AQUI)
_loc = {}
if os.path.exists(SKILL + "/local/rutas.json"):
    _loc = json.load(open(SKILL + "/local/rutas.json", encoding="utf-8"))
CASA = os.path.expanduser("~").replace("\\", "/")


def _primero(clave, env, *cands):
    for c in [os.environ.get(env), _loc.get(clave), *cands]:
        if c and os.path.exists(os.path.expanduser(c)):
            return os.path.expanduser(c).replace("\\", "/").rstrip("/")
    return None


KIT = _primero("kit", "ASCENT_KIT", CASA + "/agencia-kit-edicion")
K = KIT + "/scripts" if KIT else None
FUENTES = KIT + "/fuentes-ascent" if KIT else None
SFX = KIT + "/sfx-ascent" if KIT else None
if sys.platform == "darwin":
    CAPCUT = _primero("capcut", "ASCENT_CAPCUT", CASA + "/Movies/CapCut/User Data/Projects/com.lveditor.draft")
else:
    CAPCUT = _primero("capcut", "ASCENT_CAPCUT",
                      os.path.join(os.environ.get("LOCALAPPDATA", ""), "CapCut/User Data/Projects/com.lveditor.draft"))
EMO = _primero("emojis", "ASCENT_EMOJIS")            # carpeta con los PNG de iPhone («2705 - tilde verde.png»)
MUS = _primero("musica", "ASCENT_MUSICA")            # biblioteca de música por marca
HF = _primero("hf_cache", "HF_HOME")                 # modelos del detector (pesan): mejor fuera del disco del sistema
PYEXE = _primero("python", "ASCENT_PY", CASA + "/.venvs/agencia/Scripts/python.exe", CASA + "/.venvs/agencia/bin/python") or sys.executable
ESTILO = AQUI + "/kit_ascent/ascent_estilo.py"      # el estilo Ascent al día (subs por sentido, --subs-y, --respetar-cortes)
KA = AQUI + "/kit_ascent"
RISER = SFX + "/ESM_Hyper_Jump_Build_Up_Rising_Riser_Cinematic_Trailer_Movie_Transition.wav" if SFX else None
CLIC = SFX + "/Mouse Click Sound Effect.mp3" if SFX else None


def fuente(nombre):
    """TikTokSans-ExtraBold.ttf, InterDisplay-Bold.ttf, Poppins-Bold.ttf… busca en el kit, en local/rutas.json y en el sistema."""
    for d in [FUENTES, SKILL + "/fuentes", *(_loc.get("fuentes_extra") or []),
              os.path.join(os.environ.get("LOCALAPPDATA", ""), "Microsoft/Windows/Fonts"), "C:/Windows/Fonts",
              CASA + "/Library/Fonts", "/Library/Fonts"]:
        if d and os.path.exists(f"{d}/{nombre}"):
            return f"{d}/{nombre}".replace("\\", "/")
    raise SystemExit(f"PARADO: no encuentro la fuente {nombre}")


def proyecto(nombre_o_ruta):
    """Carpeta del proyecto de CapCut: acepta el nombre («MarcaB G93 19-12») o una ruta (una copia de prueba)."""
    if os.path.isdir(nombre_o_ruta):
        return nombre_o_ruta.replace("\\", "/")
    p = f"{CAPCUT}/{nombre_o_ruta}"
    if not os.path.isdir(p):
        raise SystemExit(f"PARADO: no existe el proyecto «{nombre_o_ruta}» en {CAPCUT}")
    return p


if __name__ == "__main__":
    for k, v in [("kit", KIT), ("capcut", CAPCUT), ("emojis", EMO), ("musica", MUS), ("python", PYEXE), ("riser", RISER)]:
        print(f"{k:8} {v if v and os.path.exists(v) else ('no hay (opcional: sale de cada paquete)' if k in ('emojis', 'musica') else 'FALTA  ← ponelo en local/rutas.json')}")
