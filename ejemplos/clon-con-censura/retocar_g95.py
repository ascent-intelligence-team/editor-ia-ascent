"""EJEMPLO REAL de retoque en el lugar (proyecto que la persona ya editó). Lo común ya está en proyecto.py.
Jeis 18-12, G95 (SU proyecto, ya editado: voz cortada en pedazos y clips cambiados; se toca en el lugar con respaldo):
  1. subtítulos rehechos sobre SU línea de tiempo (cada palabra de la voz se ubica en el pedazo de voz donde quedó)
  2. cuadritos de TikTok (caja blanca, letra negra TikTok Sans) con el ✅ verde de iPhone en lo importante;
     el «recordatorio» va como lista que se arma de a un renglón (Hoja entera ✅, Tripa larga ✅, …)
  3. música elegante de MarcaB + riser al arranque
Todo se arma con el kit en un borrador aparte (EDICION/G95-retoque) y se trasplanta. CapCut CERRADO.
"""
import copy, glob, json, os, shutil, subprocess, sys, time
E = os.getcwd().replace("\\", "/")
AQUI = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/")
HERR = os.environ.get("EDITOR_IA_HERR") or os.path.expanduser("~/.claude/skills/editor-ia-ascent/herramientas").replace("\\", "/")
sys.path.insert(0, HERR)
import rutas
exec(open(AQUI + "/armar.py", encoding="utf-8").read().split("VIDEOS = {")[0])

PROY = rutas.proyecto("MarcaB G95 19-12")
RISER = rutas.RISER
EMO = rutas.EMO

if b"capcut" in subprocess.run("tasklist" if os.name == "nt" else ["ps", "-A"], capture_output=True).stdout.lower():
    raise SystemExit("PARADO: CapCut está abierto (cerralo del todo)")
bk = f"{E}/_respaldo-G95-jeis-{time.strftime('%H%M')}"
shutil.copytree(PROY, bk)
print("respaldo:", bk)

drafts = [PROY + "/draft_content.json"] + glob.glob(PROY + "/Timelines/*/draft_content.json")
D = json.load(open(drafts[-1], encoding="utf-8"))
A = {m["id"]: os.path.basename(m["path"].replace("\\", "/")) for m in D["materials"]["audios"]}
pedazos = []
for t in D["tracks"]:
    for s in t["segments"]:
        if A.get(s["material_id"]) == "G95-voz.wav":
            sr, tr = s["source_timerange"], s["target_timerange"]
            pedazos.append((sr["start"] / 1e6, sr["duration"] / 1e6, tr["start"] / 1e6, s.get("speed", 1.0) or 1.0))
pedazos.sort(key=lambda p: p[2])
total = D["duration"] / 1e6
print(len(pedazos), "pedazos de voz · total", round(total, 2))


def en_linea(t):
    for a, d, s, v in pedazos:
        if a - 0.02 <= t <= a + d + 0.02:
            return s + min(max(t - a, 0), d) / v
    return None


vf, vw, ws = voz("G95")
linea = []
for w in ws:
    s, e = en_linea(w["s"]), en_linea(w["e"])
    if s is None and e is None:
        continue                               # palabra que él cortó
    s = s if s is not None else e - 0.15
    e = e if e is not None else s + 0.15
    linea.append(dict(w, s=round(s, 3), e=round(max(e, s + 0.05), 3)))
print(len(linea), "de", len(ws), "palabras quedan en su corte")

subs = subs_grupos(linea, 3, antes=("hoja", "tripa", "torcido", "liga", "humedad"), desde=en_linea(29.1) or 0)
for x in subs:
    x["text"] = (x["text"].replace("burley", "Burley").replace("criollo", "Criollo").replace("argentina", "Argentina")
                 .replace("toca el", "tocá el").replace("probarlo", "probalo"))


def T(p, desde=0.0):
    return next(w["s"] for w in linea if limpio(w["w"]).lower() == p and w["s"] >= desde)


out = f"{E}/EDICION/G95-retoque"
os.makedirs(out + "/cuadritos", exist_ok=True)
F = ImageFont.truetype(FONT_B, 50)
chk = Image.open(glob.glob(EMO + "/2705 - *.png")[0]).convert("RGBA").resize((56, 56), Image.LANCZOS)


def cuadrito(txt, y_px, nombre):
    """Caja blanca de TikTok con letra negra y el ✅ de iPhone al lado, en un PNG del tamaño del lienzo."""
    x0, y0, x1, y1 = F.getbbox(txt)
    ancho, alto = (x1 - x0) + 34 + 14 + 56 + 34, 92
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bx = int((W - ancho) / 2)
    dr = ImageDraw.Draw(im)
    dr.rounded_rectangle([bx, y_px, bx + ancho, y_px + alto], radius=18, fill=(255, 255, 255, 255))
    dr.text((bx + 34 - x0, y_px + (alto - (y1 - y0)) / 2 - y0), txt, font=F, fill=(0, 0, 0))
    im.alpha_composite(chk, (bx + 34 + (x1 - x0) + 14, y_px + (alto - 56) // 2))
    f = f"{out}/cuadritos/{nombre}.png"
    im.save(f)
    return f


fin_lista = T("si", T("hecho"))
cuadros = [("Desafío aceptado", T("desafío"), T("el", T("aceptado")), 330),
           ("Petit Robusto x3 · $35.900", T("petit"), T("no", T("pesos")), 330),
           ("Toro x3 · $50.100", T("toro"), T("todavía"), 330),
           ("10% OFF en tu primera compra", T("sumale"), T("y", T("compra")), 330)]
lista = ["hoja", "tripa", "torcido", "liga", "humedad", "hecho"]
textos_l = ["Hoja entera", "Tripa larga", "Torcido a mano", "Burley y Criollo", "Humedad controlada", "Hecho en Argentina"]
for k, (p, txt) in enumerate(zip(lista, textos_l)):
    cuadros.append((txt, T(p, T("recordatorio")), fin_lista, 250 + k * 108))
broll = []
for k, (txt, a, b, y) in enumerate(cuadros):
    broll.append({"file": cuadrito(txt, y, f"{k:02d}"), "kind": "full", "start": round(a, 3), "dur": round(b - a, 3),
                  "scale": 1.0, "tx": 0.0, "ty": 0.0, "tapa": True})
    print(f"   ✅ {txt}: {a:.2f}-{b:.2f}")

plan = json.load(open(f"{E}/EDICION/G95/plan.json", encoding="utf-8"))
plan.update(name="MarcaB G95 retoque", duration=round(total, 3), broll=broll, textos=[],
            subs=[dict(s, y=960) for s in subs],
            music=musica(MUS + "marcab-jazz-late-night-club-alexmorgan.mp3", lufs(vw), bajo=15.0),
            sfx=[{"file": RISER, "start": 0.0, "volume_db": -12, "full": True, "why": "riser de intriga al arranque"}])
pf = out + "/plan.json"
json.dump(plan, open(pf, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
with open(out + "/SUBTITULOS.txt", "w", encoding="utf-8") as f:
    f.write("\n".join(f"{s['start']:6.2f}-{s['end']:6.2f}  {s['text']}" for s in subs))
d = out + "/capcut_draft"
shutil.rmtree(d, ignore_errors=True)
subprocess.run(PY + [K + "/capcut_draft.py", "--plan", pf, "--out", d, "--name", plan["name"]], check=True)
subprocess.run(PY + [rutas.ESTILO, d, "--sin-transiciones", "--sin-zoom", "--sin-sfx", "--subs", "normal",
                     "--palabras", "3", "--respetar-cortes", "--subs-y", "-0.34", "--subs-escala", "0.5"], check=True)
don = json.load(open(glob.glob(d + "/**/Timelines/*/draft_content.json", recursive=True)[0], encoding="utf-8"))
DV = {m["id"]: m["path"].replace("\\", "/") for m in don["materials"]["videos"]}
DT = {m["id"]: m for m in don["materials"]["texts"]}


def por_id(dd):
    r = {}
    for k, l in dd["materials"].items():
        if isinstance(l, list):
            for x in l:
                if isinstance(x, dict) and "id" in x:
                    r[x["id"]] = (k, x)
    return r


nuevas = [t for t in don["tracks"] if t["type"] == "audio"]
nuevas += [t for t in don["tracks"] if t["type"] == "text" and any(DT[s["material_id"]].get("type") == "subtitle"
                                                                    for s in t["segments"])]
nuevas += [t for t in don["tracks"] if t["type"] == "video" and t["segments"]
           and all("/cuadritos/" in DV.get(s["material_id"], "") for s in t["segments"])]
M = por_id(don)
for f in drafts:
    dd = json.load(open(f, encoding="utf-8"))
    TT = {m["id"]: m for m in dd["materials"]["texts"]}
    sacados = 0
    for t in dd["tracks"]:                     # fuera SUS subtítulos viejos (quedaron corridos); el cartel de envío queda
        if t["type"] == "text":
            n = len(t["segments"])
            t["segments"] = [s for s in t["segments"] if TT.get(s["material_id"], {}).get("type") != "subtitle"]
            sacados += n - len(t["segments"])
    dd["tracks"] = [t for t in dd["tracks"] if t["type"] != "text" or t["segments"]]
    tiene = por_id(dd)
    for t in nuevas:
        t2 = copy.deepcopy(t)
        for s in t2["segments"]:
            for r in [s["material_id"]] + s.get("extra_material_refs", []):
                if r in M and r not in tiene:
                    k, x = M[r]
                    dd["materials"].setdefault(k, []).append(copy.deepcopy(x))
                    tiene[r] = (k, x)
        dd["tracks"].append(t2)
    json.dump(dd, open(f, "w", encoding="utf-8"), ensure_ascii=False)
    print("listo:", f[-60:], "· subtítulos viejos sacados", sacados, "· nuevos", len(subs))
