"""Tocar un proyecto de CapCut YA INSTALADO sin reinstalarlo (lo que Jeis ya editó no se pisa).
Siempre: CapCut CERRADO del todo, respaldo antes, y se escriben los dos draft_content.json (raíz y Timelines/<id>/).
<proyecto> = el nombre en CapCut («MarcaB G93 19-12») o la ruta de una COPIA para probar primero.

  python -P proyecto.py estado      <proyecto>                    pistas, tiempos, refs rotas, archivos que faltan, ¿lo editó él?
  python -P proyecto.py esperar                                   espera a que CapCut se cierre (5 chequeos seguidos)
  python -P proyecto.py cambiar-clip <proyecto> --viejo "B2 stock limitado.mp4" --nuevo <archivo> [--desde 1.75]
  python -P proyecto.py subs-y      <proyecto> --y 0 [--desde 0 --hasta 2.8] [--timeline 3] [--clip "05"]
        --clip: solo los subtítulos que caen sobre ese clip (el nombre del archivo empieza así), en todas las líneas de tiempo.
  python -P proyecto.py capas       <proyecto>                    deja los zooms por DEBAJO de subtítulos y carteles
  python -P proyecto.py zooms       <proyecto> --tramos "4.5-11.9,13-20" --timeline 1 [--rango 0.12 --velocidad 0.06]
        «Lentes de zoom» sobre esos tramos (segundos de ESA línea de tiempo), debajo de los textos. Nunca en el segundo 0.
  python -P proyecto.py sacar-texto <proyecto> "TABAQUERÍAS" ["OTRO"]
  python -P proyecto.py estilo-texto <proyecto> --textos "Hoja Entera|No es tu culpa" [--fuente InterDisplay-Bold.ttf] [--sin-borde] [--sombra]
  python -P proyecto.py trasplantar <proyecto> --donante <carpeta del borrador> [--audio] [--textos "Semana 1|Semana 2"]
                                    [--subs] [--sacar-subs] [--videos "/carteles/"]
        trae pistas de un borrador «donante» armado con el kit (carteles, música, riser, subtítulos nuevos) a SU proyecto.

Como módulo: from proyecto import abrir, guardar, cerrado, respaldo, tiempos_de
"""
import copy, glob, json, os, shutil, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rutas

US = 1_000_000


def cerrado():
    return b"capcut" not in subprocess.run("tasklist" if os.name == "nt" else ["ps", "-A"], capture_output=True).stdout.lower()


def esperar(max_s=3600, seguidos=5):
    n = 0
    for _ in range(max_s):
        n = n + 1 if cerrado() else 0
        if n >= seguidos:
            return True
        time.sleep(1)
    return False


def drafts(p):
    return [p + "/draft_content.json"] + sorted(glob.glob(p + "/Timelines/*/draft_content.json"))


def es_del_capcut(p):
    return bool(rutas.CAPCUT) and os.path.normcase(os.path.abspath(p)).startswith(os.path.normcase(os.path.abspath(rutas.CAPCUT)))


def respaldo(p, donde=None):
    dst = os.path.join(donde or os.getcwd(), f"_respaldo-{os.path.basename(p)}-{time.strftime('%d-%H%M%S')}")
    shutil.copytree(p, dst)
    print("respaldo:", dst)
    return dst


def abrir(f):
    return json.load(open(f, encoding="utf-8"))


def guardar(f, d):
    json.dump(d, open(f, "w", encoding="utf-8"), ensure_ascii=False)


def antes_de_escribir(p):
    if es_del_capcut(p):
        if not cerrado():
            raise SystemExit("PARADO: CapCut está abierto. Pedile a la persona que lo cierre DEL TODO (no lo cierres vos) "
                             "y decile claro que el cambio todavía NO está en su proyecto.")
        respaldo(p)


def textos(d):
    out = {}
    for m in d["materials"].get("texts", []):
        try:
            out[m["id"]] = json.loads(m["content"]).get("text", "")
        except Exception:
            out[m["id"]] = ""
    return out


def medios(d):
    return {m["id"]: (m.get("path") or "").replace("\\", "/") for k in ("videos", "audios") for m in d["materials"].get(k, [])}


def por_id(d):
    r = {}
    for k, l in d["materials"].items():
        if isinstance(l, list):
            for x in l:
                if isinstance(x, dict) and "id" in x:
                    r[x["id"]] = (k, x)
    return r


def revisar(d):
    ids = set(por_id(d))
    rotas = sum(r not in ids for t in d["tracks"] for s in t["segments"] for r in [s["material_id"]] + s.get("extra_material_refs", []))
    faltan = sorted({p for p in medios(d).values() if p and not p.startswith("##_draftpath") and not os.path.exists(p)})   # ##_draftpath = clips compuestos propios de CapCut
    return rotas, faltan


def tiempos_de(d, empieza_con):
    """{nombre de clip: segundo en que arranca en SU línea de tiempo} para ubicar lo nuevo en sus tiempos."""
    M, out = medios(d), {}
    for t in d["tracks"]:
        for s in t["segments"]:
            n = os.path.basename(M.get(s["material_id"], ""))
            if n.startswith(empieza_con):
                out.setdefault(n, s["target_timerange"]["start"] / US)
    return out


def pedazos_de_voz(d, archivo):
    """[(inicio en el audio, duración, inicio en la línea, velocidad)] de una voz en off que él cortó en pedazos."""
    M, out = medios(d), []
    for t in d["tracks"]:
        for s in t["segments"]:
            if os.path.basename(M.get(s["material_id"], "")) == archivo:
                sr, tr = s["source_timerange"], s["target_timerange"]
                out.append((sr["start"] / US, sr["duration"] / US, tr["start"] / US, s.get("speed") or 1.0))
    return sorted(out, key=lambda p: p[2])


def en_su_linea(pedazos, t):
    """Segundo del audio original → segundo en su línea de tiempo (None si esa parte la cortó)."""
    for a, dd, s, v in pedazos:
        if a - 0.02 <= t <= a + dd + 0.02:
            return s + min(max(t - a, 0), dd) / v
    return None


# ------------------------------------------------------------------ comandos
ZONA_MIN = -0.5      # altura y de CapCut (+1 arriba, −1 abajo). Más abajo, los botones y el texto de la app tapan el subtítulo al publicar.


def subtitulos(d):
    S = {m["id"] for m in d["materials"].get("texts", []) if m.get("type") == "subtitle"}
    return [s for t in d["tracks"] if t["type"] == "text" for s in t["segments"] if s["material_id"] in S or t.get("flag") == 1]


def fuera_de_zona(d):
    T = textos(d)
    return sorted((s["target_timerange"]["start"] / US, s["clip"]["transform"]["y"], T.get(s["material_id"], ""))
                  for s in subtitulos(d) if s.get("clip") and s["clip"]["transform"]["y"] < ZONA_MIN)


def zoom_encima(d):
    tipos = [t["type"] for t in d["tracks"]]
    return "text" in tipos and "effect" in tipos[tipos.index("text"):]


def ordenar_capas(d):
    """Los efectos (zoom) que quedaron encima de un texto bajan a justo antes del primer texto. No se toca nada más."""
    T = d["tracks"]
    i = next((k for k, t in enumerate(T) if t["type"] == "text"), None)
    if i is None:
        return 0
    arriba = [t for t in T[i:] if t["type"] == "effect"]
    if arriba:
        d["tracks"] = T[:i] + arriba + [t for t in T[i:] if t["type"] != "effect"]
        for k, t in enumerate(d["tracks"]):
            for s in t["segments"]:
                s["track_render_index"] = k
    return len(arriba)


def de_timeline(p, timeline):
    fs = drafts(p)
    if timeline:
        ids = [t["id"] for t in abrir(p + "/Timelines/project.json")["timelines"]]
        fs = [f for f in fs if ids[timeline - 1] in f] + ([fs[0]] if timeline == 1 else [])
    return fs


def cmd_capas(p):
    antes_de_escribir(p)
    for f in drafts(p):
        d = abrir(f)
        n = ordenar_capas(d)
        if n:
            guardar(f, d)
        print(os.path.relpath(f, p), "· zooms bajados debajo de los textos:", n)


def cmd_zooms(p, tramos, timeline, rango, velocidad):
    tr = [tuple(float(x) for x in t.split("-")) for t in tramos.split(",") if t.strip()]
    if not tr or any(a < 0.5 or b <= a for a, b in tr):
        raise SystemExit("PARADO: cada tramo es inicio-fin en segundos, y ninguno arranca en el segundo 0 (nada de efecto al inicio).")
    pre = rutas.KIT + "/presets"
    mat0 = abrir(pre + "/fx_lentes_zoom.json"); tpl = abrir(pre + "/fx_lentes_zoom_seg.json")
    if not os.path.exists(mat0.get("path", "")):
        mat0["path"] = ""                                  # CapCut lo baja solo por effect_id
    for q in mat0.get("adjust_params", []):
        if q.get("name") == "effects_adjust_range":
            q["value"] = rango
        if q.get("name") == "effects_adjust_speed":
            q["value"] = velocidad
    antes_de_escribir(p)
    nid = lambda: __import__("uuid").uuid4().hex.upper()
    for f in de_timeline(p, timeline):
        d = abrir(f)
        pista = dict(copy.deepcopy(tpl["track"]), id=nid(), segments=[])
        for a, b in tr:
            b = min(b, d["duration"] / US)
            if b - a < 0.3:
                continue
            m = dict(copy.deepcopy(mat0), id=nid()); d["materials"].setdefault("video_effects", []).append(m)
            x0, x1 = round(a * 30) * US // 30, round(b * 30) * US // 30
            pista["segments"].append(dict(copy.deepcopy(tpl["segment"]), id=nid(), material_id=m["id"],
                                          target_timerange={"start": x0, "duration": x1 - x0}))
        i = next((k for k, t in enumerate(d["tracks"]) if t["type"] == "text"), len(d["tracks"]))
        d["tracks"].insert(i, pista)
        ordenar_capas(d)
        for k, t in enumerate(d["tracks"]):
            for s in t["segments"]:
                s["track_render_index"] = k
        guardar(f, d)
        print(os.path.relpath(f, p), "· zooms puestos", len(pista["segments"]), "· pista", i, "(debajo de los textos)")


def cmd_estado(p):
    print("CapCut:", "cerrado" if cerrado() else "ABIERTO (no escribir)")
    pj = p + "/Timelines/project.json"
    if os.path.exists(pj):
        print("líneas de tiempo:", [t["name"] for t in abrir(pj)["timelines"]])
    for f in drafts(p):
        d = abrir(f)
        T, M = textos(d), medios(d)
        M.update({m["id"]: m.get("name", "") for m in d["materials"].get("video_effects", [])})
        rot, fal = revisar(d)
        print(f"\n== {os.path.relpath(f, p)} · guardado {time.strftime('%d-%m %H:%M', time.localtime(os.path.getmtime(f)))} · "
              f"{d['duration'] / US:.2f} s · refs rotas {rot} · archivos que faltan {len(fal)}")
        for x in fal:
            print("   FALTA", x)
        for i, t in enumerate(d["tracks"]):
            segs = sorted(t["segments"], key=lambda s: s["target_timerange"]["start"])
            desc = " | ".join(f"{s['target_timerange']['start'] / US:.1f} {(T.get(s['material_id']) or os.path.basename(M.get(s['material_id'], '?')))[:16]}"
                              for s in segs[:8])
            print(f"   {i} {t['type']:5} {len(segs):3}  {desc}{' …' if len(segs) > 8 else ''}")
        if zoom_encima(d):
            print("   OJO: hay un zoom por ENCIMA de los subtítulos o carteles → proyecto.py capas")
        bajos = fuera_de_zona(d)
        if bajos:
            print(f"   OJO: {len(bajos)} subtítulos debajo de la zona segura (y < {ZONA_MIN}), no se leen al publicar → subs-y --clip: "
                  + " | ".join(f"{a:.1f} s y {y:.2f} «{x[:14]}»" for a, y, x in bajos[:6]) + (" …" if len(bajos) > 6 else ""))
    ant = glob.glob(p + "/draft_content.json.antes-ascent")
    if ant and os.path.getmtime(p + "/draft_content.json") - os.path.getmtime(ant[0]) > 600:
        print("\nOJO: el proyecto se guardó después de la instalación → la persona lo EDITÓ. No reinstalar: retocar adentro.")


def cmd_cambiar_clip(p, viejo, nuevo, desde):
    nuevo = os.path.abspath(nuevo).replace("\\", "/")
    if not os.path.exists(nuevo):
        raise SystemExit("PARADO: no existe " + nuevo)
    info = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height:format=duration",
                           "-of", "csv=p=0", nuevo], capture_output=True, text=True).stdout.split()
    w, h = (int(x) for x in info[0].strip(",").split(",")[:2])
    dur = float(info[-1])
    antes_de_escribir(p)
    for f in drafts(p):
        d = abrir(f)
        ids = {m["id"] for m in d["materials"]["videos"] if os.path.basename(m["path"].replace("\\", "/")) == viejo}
        ids &= {s["material_id"] for t in d["tracks"] for s in t["segments"]}
        n = 0
        for m in d["materials"]["videos"]:
            if m["id"] in ids:
                m.update(path=nuevo, material_name=os.path.basename(nuevo), duration=int(dur * US), width=w, height=h)
        for t in d["tracks"]:
            for s in t["segments"]:
                if s["material_id"] in ids:
                    largo = s["source_timerange"]["duration"] / US
                    if desde + largo > dur:
                        raise SystemExit(f"PARADO: el clip nuevo dura {dur:.2f} s y hace falta {desde + largo:.2f}")
                    s["source_timerange"]["start"] = int(desde * US)
                    n += 1
        guardar(f, d)
        print(os.path.relpath(f, p), "· clips cambiados", n, "· revisión", revisar(abrir(f)))


def cmd_subs_y(p, y, desde, hasta, timeline, clip=None):
    antes_de_escribir(p)
    for f in de_timeline(p, timeline):
        d = abrir(f)
        M = medios(d)
        V = [(s["target_timerange"]["start"] / US, (s["target_timerange"]["start"] + s["target_timerange"]["duration"]) / US)
             for t in d["tracks"] if t["type"] == "video" for s in t["segments"]
             if clip and os.path.basename(M.get(s["material_id"], "")).lower().startswith(clip.lower())]
        n = 0
        for s in subtitulos(d):
            a = s["target_timerange"]["start"] / US
            if desde - 0.02 <= a < hasta - 0.05 and (not clip or any(p0 - 0.06 <= a < p1 - 0.06 for p0, p1 in V)):
                s["clip"]["transform"]["y"] = y
                n += 1
        guardar(f, d)
        print(os.path.relpath(f, p), "· subtítulos movidos", n)


def cmd_sacar_texto(p, palabras):
    quita = {x.strip().upper().rstrip(".,") for x in palabras}
    antes_de_escribir(p)
    for f in drafts(p):
        d = abrir(f)
        T, n = textos(d), 0
        for t in d["tracks"]:
            if t["type"] == "text":
                k = len(t["segments"])
                t["segments"] = [s for s in t["segments"] if T.get(s["material_id"], "").strip().upper().rstrip(".,") not in quita]
                n += k - len(t["segments"])
        guardar(f, d)
        print(os.path.relpath(f, p), "· textos sacados", n)


def cmd_estilo_texto(p, cuales, fuente, sin_borde, sombra):
    ff = rutas.fuente(fuente) if fuente else None
    SOM = {"thickness_projection_angle": -45, "thickness_projection_enable": False, "diffuse": 0.031, "alpha": 0.42, "distance": 0,
           "angle": 0, "thickness_projection_distance": 0, "content": {"render_type": "solid", "solid": {"color": [0, 0, 0]}}}
    antes_de_escribir(p)
    for f in drafts(p):
        d = abrir(f)
        n = 0
        for m in d["materials"]["texts"]:
            c = json.loads(m["content"])
            if c.get("text") not in cuales:
                continue
            for st in c["styles"]:
                if sin_borde:
                    st.pop("strokes", None)
                if ff:
                    st["font"] = {"id": "", "path": ff}
                if sombra:
                    st["shadows"] = [SOM]
            if ff:
                m["font_path"] = ff
            if sin_borde:
                m.update(border_width=0.0, border_color="")
            if sombra:
                m.update(has_shadow=True, shadow_alpha=0.42, shadow_color="#000000", shadow_smoothing=0.56, shadow_distance=0.0)
            m["content"] = json.dumps(c, ensure_ascii=False)
            n += 1
        guardar(f, d)
        print(os.path.relpath(f, p), "· textos retocados", n)


def cmd_trasplantar(p, donante, audio, cuales_textos, subs, sacar_subs, videos):
    fd = glob.glob(donante + "/**/Timelines/*/draft_content.json", recursive=True) or glob.glob(donante + "/**/draft_content.json", recursive=True)
    if not fd:
        raise SystemExit("PARADO: no encuentro el borrador donante en " + donante)
    don = abrir(fd[0])
    DT, DM = textos(don), medios(don)
    tipo = {m["id"]: m.get("type") for m in don["materials"]["texts"]}
    nuevas = []
    for t in don["tracks"]:
        segs = t["segments"]
        if t["type"] == "audio" and audio:
            nuevas.append(t)
        elif t["type"] == "text":
            q = [s for s in segs if (subs and tipo.get(s["material_id"]) == "subtitle")
                 or (cuales_textos and DT.get(s["material_id"], "").lower() in {x.lower() for x in cuales_textos})]
            if q:
                nuevas.append(dict(t, segments=q))
        elif t["type"] == "video" and videos and segs and all(videos in DM.get(s["material_id"], "") for s in segs):
            nuevas.append(t)
    if not nuevas:
        raise SystemExit("PARADO: el donante no tiene nada de lo pedido")
    M = por_id(don)
    antes_de_escribir(p)
    for f in drafts(p):
        d = abrir(f)
        if sacar_subs:                               # sus subtítulos viejos quedaron corridos: salen; los carteles quedan
            S = {m["id"] for m in d["materials"]["texts"] if m.get("type") == "subtitle"}
            for t in d["tracks"]:
                if t["type"] == "text":
                    t["segments"] = [s for s in t["segments"] if s["material_id"] not in S]
            d["tracks"] = [t for t in d["tracks"] if t["type"] != "text" or t["segments"]]
        tiene, ya = por_id(d), {t.get("id") for t in d["tracks"]}
        n = 0
        for t in nuevas:
            t2 = copy.deepcopy(t)
            if t2.get("id") in ya:
                continue
            for s in t2["segments"]:
                for r in [s["material_id"]] + s.get("extra_material_refs", []):
                    if r in M and r not in tiene:
                        k, x = M[r]
                        d["materials"].setdefault(k, []).append(copy.deepcopy(x))
                        tiene[r] = (k, x)
            d["tracks"].append(t2)
            n += 1
        guardar(f, d)
        print(os.path.relpath(f, p), "· pistas traídas", n, "· revisión", revisar(abrir(f)))


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        raise SystemExit(__doc__)
    op = lambda k, dflt=None: a[a.index(k) + 1] if k in a else dflt
    c = a[0]
    if c == "esperar":
        ok = esperar()
        print("CERRADO" if ok else "SIGUE ABIERTO: no se tocó nada")
        sys.exit(0 if ok else 1)
    P = rutas.proyecto(a[1])
    if c == "estado":
        cmd_estado(P)
    elif c == "cambiar-clip":
        cmd_cambiar_clip(P, op("--viejo"), op("--nuevo"), float(op("--desde", 0)))
    elif c == "subs-y":
        cmd_subs_y(P, float(op("--y", 0)), float(op("--desde", 0)), float(op("--hasta", 1e9)), int(op("--timeline", 0)), op("--clip"))
    elif c == "capas":
        cmd_capas(P)
    elif c == "zooms":
        cmd_zooms(P, op("--tramos", ""), int(op("--timeline", 0)), float(op("--rango", 0.12)), float(op("--velocidad", 0.06)))
    elif c == "sacar-texto":
        cmd_sacar_texto(P, [x for x in a[2:] if not x.startswith("--")])
    elif c == "estilo-texto":
        cmd_estilo_texto(P, op("--textos", "").split("|"), op("--fuente"), "--sin-borde" in a, "--sombra" in a)
    elif c == "trasplantar":
        cmd_trasplantar(P, op("--donante"), "--audio" in a, (op("--textos") or "").split("|") if op("--textos") else [],
                        "--subs" in a, "--sacar-subs" in a, op("--videos"))
    else:
        raise SystemExit(__doc__)
