"""EJEMPLO REAL de retoque en el lugar (proyecto que la persona ya editó). Lo común ya está en proyecto.py.
Jeis 18-12, G93 (SU proyecto ya editado: se toca en el lugar, con respaldo antes; CapCut CERRADO):
  1. pip también en «tabaquerías» (audio del 01 C1) y fuera el subtítulo «TABAQUERÍAS»
  2. carteles arriba tipo TikTok, caja roja y letra blanca TikTok Sans: «Semana 1», «Semana 2», «Mes 1»
  3. música elegante de MarcaB (jazz de club) bajo la voz + riser al arranque (intriga)
Las pistas nuevas se arman con el kit en un borrador aparte (EDICION/G93-retoque) y se trasplantan a su proyecto.

  python -P retocar_g93.py
"""
import copy, glob, json, os, shutil, subprocess, sys, time
E = os.getcwd().replace("\\", "/")
AQUI = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/")
HERR = os.environ.get("EDITOR_IA_HERR") or os.path.expanduser("~/.claude/skills/editor-ia-ascent/herramientas").replace("\\", "/")
sys.path.insert(0, HERR)
import rutas
exec(open(HERR + "/base.py", encoding="utf-8").read())
import censurar  # noqa: E402

PROY = rutas.proyecto("MarcaB G93 19-12")
RISER = rutas.RISER
CARTELES = ("Semana 1", "Semana 2", "Mes 1")

if b"capcut" in subprocess.run("tasklist" if os.name == "nt" else ["ps", "-A"], capture_output=True).stdout.lower():
    raise SystemExit("PARADO: CapCut está abierto (cerralo del todo)")

# 0. respaldo
bk = f"{E}/_respaldo-G93-jeis-{time.strftime('%H%M')}"
shutil.copytree(PROY, bk)
print("respaldo:", bk)

# 1. pip en «tabaquerías»: se rehace el audio del clip censurado que usa su proyecto (mismo archivo, misma ruta)
censurar.PALABRAS_TABACO = censurar.PALABRAS_TABACO + ("tabaquerías", "tabaquerias", "tabaquería", "tabaqueria")
src = f"{E}/G93/1 CLIPS HABLADOS/01 C1.mp4"
cen = f"{E}/G93/1 CLIPS HABLADOS/_censurado/01 C1.mp4"
wav = cen + ".a2.wav"
print("pips:", censurar.pip(src, wav, PAL[src]))
tmp = cen + ".nuevo.mp4"
subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", cen, "-i", wav, "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                "-c:a", "aac", "-b:a", "192k", "-shortest", tmp], check=True)
os.replace(tmp, cen)
os.remove(wav)

drafts = [PROY + "/draft_content.json"] + glob.glob(PROY + "/Timelines/*/draft_content.json")
D = json.load(open(drafts[-1], encoding="utf-8"))
V = {m["id"]: os.path.basename(m["path"].replace("\\", "/")) for m in D["materials"]["videos"]}
base = next(t for t in D["tracks"] if t["type"] == "video")
ini = {}
for s in base["segments"]:
    n = V.get(s["material_id"], "")[:5]
    ini.setdefault(n, s["target_timerange"]["start"] / 1e6)
total = D["duration"] / 1e6
print("arranques en su línea:", ini, "total", round(total, 2))

# 2-3. borrador donante con el kit: carteles + música + riser, en SUS tiempos
plan = json.load(open(f"{E}/EDICION/G93/plan.json", encoding="utf-8"))
plan["textos"] = [texto("Semana 1", ini["02 C2"], ini["05 C5"], "rojo", y=0.72, scale=0.55),
                  texto("Semana 2", ini["05 C5"], ini["07 C7"], "rojo", y=0.72, scale=0.55),
                  texto("Mes 1", ini["07 C7"], ini["08 C8"], "rojo", y=0.72, scale=0.55)]
voz = lufs(cen)
plan["music"] = musica(MUS + "marcab-jazz-late-night-club-alexmorgan.mp3", voz, bajo=15.0)
plan["sfx"] = [{"file": RISER, "start": 0.0, "volume_db": -12, "full": True, "why": "riser de intriga al arranque"}]
plan["duration"] = round(total, 3)
plan["pip"] = []                                       # el donante no necesita «Quitar fondo» (más rápido)
plan["name"] = "MarcaB G93 retoque"
out = f"{E}/EDICION/G93-retoque"
os.makedirs(out, exist_ok=True)
pf = out + "/plan.json"
json.dump(plan, open(pf, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
d = out + "/capcut_draft"
shutil.rmtree(d, ignore_errors=True)
subprocess.run(PY + [K + "/capcut_draft.py", "--plan", pf, "--out", d, "--name", plan["name"]], check=True)
subprocess.run(PY + [rutas.ESTILO, d, "--sin-transiciones", "--sin-zoom", "--sin-sfx"], check=True)
don = json.load(open(glob.glob(d + "/**/Timelines/*/draft_content.json", recursive=True)[0], encoding="utf-8"))
BIEN = {c.lower(): c for c in CARTELES}
DT = {}
for m in don["materials"]["texts"]:                    # caja roja TikTok, letra blanca (el estilo los pasó a minúscula)
    c = json.loads(m["content"])
    if c["text"].lower() in BIEN:
        c["text"] = BIEN[c["text"].lower()]
        m["content"] = json.dumps(c, ensure_ascii=False)
        m["background_color"] = "#FE2C55"
    DT[m["id"]] = c["text"]


def por_id(dd):
    r = {}
    for k, l in dd["materials"].items():
        if isinstance(l, list):
            for x in l:
                if isinstance(x, dict) and "id" in x:
                    r[x["id"]] = (k, x)
    return r


nuevas = [t for t in don["tracks"] if t["type"] == "audio"]
tt = next(t for t in don["tracks"] if t["type"] == "text" and any(DT.get(s["material_id"]) in CARTELES for s in t["segments"]))
tt = dict(tt, segments=[s for s in tt["segments"] if DT.get(s["material_id"]) in CARTELES])
nuevas.append(tt)
M = por_id(don)

for f in drafts:
    dd = json.load(open(f, encoding="utf-8"))
    T = {m["id"]: json.loads(m["content"])["text"] for m in dd["materials"]["texts"]}
    # fuera el subtítulo «TABAQUERÍAS» (el anterior se estira hasta el siguiente: sin hueco)
    for t in dd["tracks"]:
        if t["type"] != "text":
            continue
        quedan = [s for s in t["segments"] if T.get(s["material_id"], "").strip().upper().rstrip(".,") not in
                  ("TABAQUERÍAS", "TABAQUERIAS")]
        if len(quedan) != len(t["segments"]):
            print(os.path.basename(os.path.dirname(f)), "subtítulo TABAQUERÍAS sacado")
        t["segments"] = quedan
    ya = {t.get("id") for t in dd["tracks"]}
    tiene = por_id(dd)
    for t in nuevas:
        t2 = copy.deepcopy(t)
        if t2["id"] in ya:
            continue
        for s in t2["segments"]:
            for r in [s["material_id"]] + s.get("extra_material_refs", []):
                if r in M and r not in tiene:
                    k, x = M[r]
                    dd["materials"].setdefault(k, []).append(copy.deepcopy(x))
                    tiene[r] = (k, x)
        dd["tracks"].append(t2)
    json.dump(dd, open(f, "w", encoding="utf-8"), ensure_ascii=False)
    print("listo:", f[-70:])
