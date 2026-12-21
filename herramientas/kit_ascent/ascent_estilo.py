#!/usr/bin/env python3
"""Retoque ASCENT sobre un proyecto de CapCut armado por el kit, ANTES de instalarlo (v2 · 04-12-2026).

  python -P ascent_estilo.py "<EDICION>/capcut" [--subs tiktok|normal] [--sin-transiciones] [--sin-zoom] [--sin-sfx]

Todos los valores salen de presets/ascent-presets.json (medidos en lo que Jeis dejó editado). Se cambian ahí.
1. Subtítulos con preset:  tiktok = TikTok Sans ExtraBold, letras negras en caja blanca, frases de hasta 3 palabras.
                           normal = Inter Display Bold blanco con sombra, sin caja, de a una palabra.
   Los títulos (hook, cajas de dato) quedan en TikTok Sans ExtraBold.
2. Transiciones en cada cambio de TOMA del A-roll (no en los cortes de silencio), rotando Burn → Camera Glow →
   Barrido de destello, cada una con un swoosh de la carpeta SFX de Jeis.
3. Zoom «Lentes de zoom» suave (va y vuelve) cada ~25 s, NUNCA en el arranque. El «Zoom 2» de la primera toma se saca (Jeis 13-12).
4. Los SFX del kit (woosh, clic) se cambian por los de Jeis. Voz ×1,5. Música abajo de todo.
Toca todos los draft_content.json de la carpeta (raíz y Timelines). Deja copia .antes-ascent.
Compatibilidad: --subs-sombra = --subs normal.
"""
import copy, json, os, re, shutil, sys, uuid

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import rutas  # noqa: E402
KIT = rutas.KIT                # copia que viaja con la skill: el kit del editor puede traer una versión más vieja
PRE = json.load(open(os.path.join(KIT, "presets", "ascent-presets.json"), encoding="utf-8"))
FUENTES = os.path.join(KIT, "fuentes-ascent")
SFX_DIR = os.path.join(KIT, PRE["sfx"]["carpeta"])
CACHE_FX = os.path.expandvars("%LOCALAPPDATA%").replace("\\", "/") + "/CapCut/User Data/Cache/effect/"

_TR = {"third_resource_id": "", "source_platform": 0, "category_id": "", "category_name": "", "request_id": "",
       "is_ai_transition": False, "video_path": "", "task_id": "", "platform": "all", "type": "transition", "path": ""}
TRANSICIONES = {
    # fueguito rojo (Jeis en G36)
    "Burn": dict(_TR, name="Burn", effect_id="5F342C77-D6E5-4f9c-8B28-3236EA47CE38", resource_id="7091576396731912705",
                 duration=200000, is_overlap=False, _cache="2064375/0f42e514001c30186e1c9c68e1ebfee9"),
    # destello blanco (Jeis en G36)
    "Camera Glow": dict(_TR, name="Camera Glow", effect_id="EDA25C90-4EC3-43b5-B35A-02C253AACAB5",
                        resource_id="7480386884728917254", duration=250000, is_overlap=True),
    # Jeis en el Hook 3 de MarcaC G3
    "Barrido de destello": dict(_TR, name="Barrido de destello", effect_id="7599560105813888309",
                                resource_id="7599560105813888309", third_resource_id="0", source_platform=1, sub_type=0,
                                adjust_params=[], duration=333332, is_overlap=True, category_id="123456",
                                category_name="Transiciones",
                                _cache="7599560105813888309/212eedfd100f11fbfa06f9bb133b1ef0"),
}

# cómo guarda CapCut un subtítulo con caja (check_flag 31 = 15 + fondo; con 15 la caja NO se ve, 04-12) y uno con sombra sin caja (check_flag 39)
SUB_CAJA = {"check_flag": 23, "border_alpha": 1.0, "border_width": 0.08, "border_color": "", "shadow_alpha": 0.0,
            "has_shadow": False, "background_alpha": 1.0, "background_style": 2,
            "background_round_radius": 0.4000000059604645, "background_width": 0.2800000011920929,
            "background_height": 0.2800000011920929, "background_vertical_offset": 0.0,
            "background_horizontal_offset": 0.0}
# 04-12: la caja que SÍ se ve en CapCut = la de los títulos que puso Jeis (check_flag 23, background_style 2);
# con check_flag 15/31 y style 1 CapCut guarda la caja pero NO la dibuja.
SUB_SOMBRA = {"check_flag": 39, "border_color": "#ffffff", "shadow_alpha": 0.7276190519332886, "shadow_color": "#000000",
              "shadow_smoothing": 0.5600000135600567, "background_alpha": 0.0}
SOMBRA = {"thickness_projection_angle": -45, "thickness_projection_enable": False, "diffuse": 0.031111111864447594,
          "alpha": 0.7276190519332886, "distance": 0, "content": {"render_type": "solid", "solid": {"color": [0, 0, 0]}},
          "angle": 0, "thickness_projection_distance": 0}
US = 1_000_000
LOCAL = {"type": "extract_music", "category_name": "local", "category_id": "", "music_id": "", "source_platform": 0,
         "effect_id": "", "resource_id": "", "third_resource_id": "", "check_flag": 1, "wave_points": []}
# palabras que no cierran un subtítulo (quedan con la que sigue: «y no era» y no «dos veces y»)
DEBILES = set("y e o u a de del la el las los lo un una unos unas que en con por para mi mis tu tus su sus se me te le les al ni pero si sin es".split())


def ruta_fuente(nombre):
    """CapCut solo toma la fuente si apunta a la INSTALADA en Windows (20-11); si no está, la del kit.
    Jeis 14-12 (G15): la TikTok Sans trae letras en piezas encimadas (t, E, H…) y CapCut deja PUNTITOS donde se pisan.
    Si está instalada la «TikTok Sans Ascent» (fuentes-ascent/sin-puntitos/instalar.ps1, piezas unidas), se usa esa."""
    if nombre.startswith("TikTokSans_18pt-"):           # Jeis 15-12 (G17): la 18pt también deja puntitos
        limpia = ruta_fuente(nombre.replace("TikTokSans_18pt-", "TikTokSansAscent18pt-"))
        if os.path.exists(limpia):
            return limpia
    if nombre.startswith("TikTokSans-"):
        limpia = ruta_fuente(nombre.replace("TikTokSans-", "TikTokSansAscent-")) if "Ascent" not in nombre else None
        if limpia and os.path.exists(limpia):
            return limpia
    for base in (os.path.join(os.environ.get("LOCALAPPDATA", ""), "Microsoft", "Windows", "Fonts"),
                 os.path.join(os.environ.get("WINDIR", "C:/Windows"), "Fonts"), FUENTES):
        f = os.path.join(base, nombre)
        if os.path.exists(f):
            return f.replace("\\", "/")
    return os.path.join(FUENTES, nombre).replace("\\", "/")


def nid():
    return str(uuid.uuid4()).upper()


def buscar_material(d, mid):
    for lista in d["materials"].values():
        if isinstance(lista, list):
            for m in lista:
                if isinstance(m, dict) and m.get("id") == mid:
                    return lista, m
    return None, None


def clonar_segmento(d, seg):
    """Copia un segmento con material y extras propios (ids nuevos)."""
    s = copy.deepcopy(seg)
    s["id"] = nid()
    lista, m = buscar_material(d, seg["material_id"])
    if m is not None:
        m2 = copy.deepcopy(m); m2["id"] = nid(); lista.append(m2); s["material_id"] = m2["id"]
    refs = []
    for r in seg.get("extra_material_refs", []):
        lista, m = buscar_material(d, r)
        if m is None:
            continue
        m2 = copy.deepcopy(m); m2["id"] = nid(); lista.append(m2); refs.append(m2["id"])
    s["extra_material_refs"] = refs
    return s


def texto_de(m):
    try:
        return json.loads(m["content"]).get("text", "")
    except Exception:
        return ""


# ---------- 1. subtítulos ----------
def rearmar_subtitulos(d, P):
    """Parte todo en palabras (tiempo proporcional a las letras) y vuelve a juntar según el preset."""
    textos = {m["id"]: m for m in d["materials"].get("texts", [])}
    n = 0
    for t in d["tracks"]:
        if t["type"] != "text":
            continue
        subs = [s for s in t["segments"] if textos.get(s["material_id"], {}).get("type") == "subtitle"]
        if not subs:
            continue
        subs.sort(key=lambda s: s["target_timerange"]["start"])
        palabras = []   # (palabra, inicio, fin, segmento original)
        for s in subs:
            ws = texto_de(textos[s["material_id"]]).replace("\n", " ").split()
            if not ws:
                continue
            a, dur = s["target_timerange"]["start"], s["target_timerange"]["duration"]
            tot = sum(len(w) + 1 for w in ws)
            acc = 0
            for w in ws:
                i = a + dur * acc // tot
                acc += len(w) + 1
                palabras.append([w, i, a + dur * acc // tot, s])
        grupos, g = [], []
        for p in palabras:
            if g:
                txt = " ".join(x[0] for x in g + [p])
                corta = g[-1][0][-1:] in ".?!,;:"
                hueco = p[1] - g[-1][2] > 0.2 * US
                otro = P.get("respetar_cortes") and p[3] is not g[-1][3]     # no juntar dos subtítulos del kit (ya van por sentido)
                if corta or hueco or otro:
                    grupos.append(g); g = []
                # G14 ARG 15-12: con --respetar-cortes los trozos ya vienen por sentido; se toleran 3 letras más
                # (y no cuenta el signo del final) para no dejar «mío» o «lindo» solos
                elif len(g) >= P["palabras_max"] or len(txt.rstrip(".,;:!?»")) > P["letras_max"] + (3 if P.get("respetar_cortes") else 0):
                    resto = []
                    while len(g) > 1 and g[-1][0].lower() in DEBILES:
                        resto.insert(0, g.pop())
                    grupos.append(g); g = resto
            g.append(p)
        if g:
            grupos.append(g)
        nuevos = []
        for g in grupos:
            s = clonar_segmento(d, g[0][3])
            s["target_timerange"] = {"start": g[0][1], "duration": max(g[-1][2] - g[0][1], 100000)}
            if s.get("source_timerange"):
                s["source_timerange"] = dict(s["target_timerange"])
            m = buscar_material(d, s["material_id"])[1]
            c = json.loads(m["content"])
            c["text"] = " ".join(x[0] for x in g)
            if P.get("sin_puntuacion", True):      # Jeis 14-12 (G15): subtítulos sin «,» ni «.» (1.5 se respeta)
                c["text"] = re.sub(r"\s{2,}", " ", re.sub(r"(?<!\d)[.,]|[.,](?!\d)", "", c["text"])).strip()
            m["content"] = json.dumps(c, ensure_ascii=False)
            nuevos.append(s)
        viejos = {s["id"] for s in subs}
        ids_mat = {s["material_id"] for s in subs}
        t["segments"] = [s for s in t["segments"] if s["id"] not in viejos] + nuevos
        d["materials"]["texts"] = [m for m in d["materials"]["texts"] if m["id"] not in ids_mat]
        n += len(nuevos)
    return n


def estilo_textos(d, P, fuente_titulos):
    ff_sub, ff_tit = ruta_fuente(P["fuente"]), ruta_fuente(fuente_titulos)
    subs_ids = set()
    for m in d["materials"].get("texts", []):
        sub = m.get("type") == "subtitle"
        ff = ff_sub if sub else ff_tit
        m["font_path"] = ff
        # Jeis 14-12 (G24): «puntitos en las letras». La plantilla trae negrita falsa (bold_width 0.008) encima de una
        # fuente ExtraBold: CapCut engorda el contorno y donde se cruzan los trazos quedan puntitos. Fuera.
        m["bold_width"] = 0.0
        if sub:
            subs_ids.add(m["id"])
            m.update(SUB_CAJA if P["caja"] else SUB_SOMBRA)
            if P["sombra"]:      # Jeis 04-12: opacidad de la sombra 42 (CapCut traía 70)
                m["shadow_alpha"] = P.get("sombra_opacidad", 0.42)
            m["font_size"] = P["tamano"]
            if P["caja"]:
                m["background_color"] = P.get("color_caja", "#FFFFFF")
            m["text_color"] = "#%02X%02X%02X" % tuple(int(v * 255) for v in P["color_letra"])
        try:
            c = json.loads(m["content"])
        except Exception:
            continue
        if not sub and P.get("todo_minusculas") and c.get("text"):
            c["text"] = c["text"].lower().replace("nad+", "NAD+")   # Jeis 04-12: en TikTok TODO en minúscula
        if sub:
            txt = c.get("text", "")
            if P.get("mayusculas"):                       # G18: la ref va en MAYÚSCULAS
                txt = txt.upper()
            elif P.get("minusculas"):
                txt = txt.lower().replace("nad+", "NAD+")
            c["text"] = txt
            m["recognize_text"] = txt
            m["words"] = {"start_time": [0], "end_time": [1000], "text": [txt]}
            st = copy.deepcopy((c.get("styles") or [{}])[0])
            st["range"] = [0, len(txt)]
            st["fill"] = {"alpha": 1.0, "content": {"render_type": "solid", "solid": {"alpha": 1.0, "color": P["color_letra"]}}}
            st["size"] = P["tamano"]
            st.pop("strokes", None)
            if P["sombra"]:
                st["shadows"] = [dict(SOMBRA, alpha=P.get("sombra_opacidad", 0.42))]
            else:
                st.pop("shadows", None)
            c["styles"] = [st]
        for s in c.get("styles", []):
            s.setdefault("font", {})["path"] = ff
            s["font"]["id"] = ""
        m["content"] = json.dumps(c, ensure_ascii=False)
    # altura y tamaño en pantalla
    for t in d["tracks"]:
        if t["type"] != "text":
            continue
        for s in t["segments"]:
            if s["material_id"] in subs_ids and s.get("clip"):
                s["clip"]["transform"]["y"] = P["altura_y"]
                s["clip"]["scale"] = {"x": P["escala"], "y": P["escala"]}
    return len(d["materials"].get("texts", []))


# ---------- 2. transiciones + swoosh ----------
def pista_aroll(d):
    vids = {v["id"]: v.get("path", "") for v in d["materials"].get("videos", [])}
    mejor = None
    for t in d["tracks"]:
        if t["type"] != "video":
            continue
        n = sum(1 for s in t["segments"] if "/aroll/" in vids.get(s["material_id"], "").replace("\\", "/"))
        if n and (mejor is None or n > mejor[0]):
            mejor = (n, t)
    return (mejor[1] if mejor else None), vids


def plantilla_sfx(d):
    auds = {a["id"]: a for a in d["materials"].get("audios", [])}
    for t in d["tracks"]:
        if t["type"] == "audio":
            for s in t["segments"]:
                p = auds.get(s["material_id"], {}).get("path", "").replace("\\", "/").lower()
                if "sfx" in p or "woosh" in p:
                    return t, s
    return None, None


def poner_audio(d, pista, plantilla, archivo, inicio_us, db):
    dur = int(PRE["sfx"]["duraciones_s"].get(archivo, 0.3) * US)
    s = clonar_segmento(d, plantilla)
    m = buscar_material(d, s["material_id"])[1]
    ruta = os.path.join(SFX_DIR, archivo).replace("\\", "/")
    m.update(LOCAL, path=ruta, name=os.path.basename(archivo), duration=dur)
    s["source_timerange"] = {"start": 0, "duration": dur}
    s["target_timerange"] = {"start": max(0, int(inicio_us)), "duration": dur}
    s["speed"] = 1.0
    s["volume"] = s["last_nonzero_volume"] = round(10 ** (db / 20), 4)
    pista["segments"].append(s)


def transiciones(d, con_sfx):
    pista, vids = pista_aroll(d)
    if not pista:
        return 0
    rot = [TRANSICIONES[n] for n in PRE["transiciones"]["rotacion"] if n in TRANSICIONES]
    tpl_track, tpl_seg = plantilla_sfx(d) if con_sfx else (None, None)
    pista_sw = None
    if tpl_seg:
        pista_sw = copy.deepcopy(tpl_track); pista_sw["id"] = nid(); pista_sw["segments"] = []
    segs = sorted(pista["segments"], key=lambda s: s["target_timerange"]["start"])
    n = 0
    for a, b in zip(segs, segs[1:]):
        fin_a = a["target_timerange"]["start"] + a["target_timerange"]["duration"]
        if abs(fin_a - b["target_timerange"]["start"]) >= 50000 or vids.get(a["material_id"]) == vids.get(b["material_id"]):
            continue
        if any((buscar_material(d, r)[1] or {}).get("type") == "transition" for r in a.get("extra_material_refs", [])):
            continue          # ya tiene una (la puso el editor)
        base = rot[n % len(rot)]
        tr = {k: v for k, v in base.items() if not k.startswith("_")}
        tr["id"] = nid()
        if base.get("_cache") and os.path.exists(CACHE_FX + base["_cache"]):
            tr["path"] = CACHE_FX + base["_cache"]
        d["materials"].setdefault("transitions", []).append(tr)
        a.setdefault("extra_material_refs", []).append(tr["id"])
        if pista_sw is not None:
            sw = PRE["sfx"]["swoosh_transicion"][n % len(PRE["sfx"]["swoosh_transicion"])]
            poner_audio(d, pista_sw, tpl_seg, sw, fin_a - tr["duration"] // 2, PRE["sfx"]["swoosh_db"])
        n += 1
    if pista_sw is not None and pista_sw["segments"]:
        d["tracks"].append(pista_sw)
    return n


def subir_voz(d):
    pista, _ = pista_aroll(d)
    if pista:
        for s in pista["segments"]:
            if s.get("volume", 1.0) > 0:
                s["volume"] = s["last_nonzero_volume"] = round(s.get("volume", 1.0) * PRE["voz_x"], 3)


# ---------- 3. zoom ----------
def zoom(d):
    Z = PRE["zoom"]
    if not Z["activo"] or any(e.get("name") == "Lentes de zoom" for e in d["materials"].get("video_effects", [])):
        return 0
    mat = json.load(open(os.path.join(KIT, "presets", "fx_lentes_zoom.json"), encoding="utf-8"))
    tpl = json.load(open(os.path.join(KIT, "presets", "fx_lentes_zoom_seg.json"), encoding="utf-8"))
    if not os.path.exists(mat.get("path", "")):
        mat["path"] = ""          # CapCut lo baja solo por effect_id
    for p in mat.get("adjust_params", []):
        if p.get("name") == "effects_adjust_range":
            p["value"] = Z["rango"]
        if p.get("name") == "effects_adjust_speed":
            p["value"] = Z["velocidad"]
    pista = copy.deepcopy(tpl["track"]); pista["id"] = nid(); pista["segments"] = []
    total, t, n = d.get("duration", 0), Z["cada_s"] * US, 0   # Jeis 13-12: nada de efecto en el arranque; el primero a los cada_s
    while t < total - 3 * US:
        m = copy.deepcopy(mat); m["id"] = nid()
        d["materials"].setdefault("video_effects", []).append(m)
        s = copy.deepcopy(tpl["segment"]); s["id"] = nid(); s["material_id"] = m["id"]
        s["target_timerange"] = {"start": int(t), "duration": int(min(Z["duracion_s"] * US, total - t))}
        pista["segments"].append(s)
        t += Z["cada_s"] * US; n += 1
    if n:      # Jeis 21-12: el zoom va SIEMPRE por debajo de subtítulos y carteles (antes de la primera pista de texto)
        d["tracks"].insert(next((k for k, t in enumerate(d["tracks"]) if t["type"] == "text"), len(d["tracks"])), pista)
    return n


# ---------- 4. SFX del kit → los de Jeis, música abajo ----------
def cambiar_sfx_kit(d):
    rem, n, k = PRE["sfx"]["reemplazos_del_kit"], 0, 0
    nuevos = {}
    for a in d["materials"].get("audios", []):
        base = os.path.basename(a.get("path", "").replace("\\", "/"))
        if a.get("name") == "Woosh":          # el woosh nativo de CapCut que pone el kit
            base = "sfx_woosh.mp3"
        if base not in rem:
            continue
        arch = rem[base]
        if arch == "swoosh":
            arch = PRE["sfx"]["swoosh_transicion"][k % len(PRE["sfx"]["swoosh_transicion"])]; k += 1
        dur = int(PRE["sfx"]["duraciones_s"].get(arch, 0.3) * US)
        a.update(LOCAL, path=os.path.join(SFX_DIR, arch).replace("\\", "/"), name=os.path.basename(arch), duration=dur)
        nuevos[a["id"]] = dur
        n += 1
    for t in d["tracks"]:
        for s in t["segments"]:
            if s["material_id"] in nuevos and s.get("source_timerange"):
                dur = nuevos[s["material_id"]]
                s["source_timerange"] = {"start": 0, "duration": min(dur, s["source_timerange"]["duration"])}
                s["target_timerange"]["duration"] = int(s["source_timerange"]["duration"] / (s.get("speed") or 1.0))
    return n


def musica_abajo(d):
    auds = {a["id"]: a.get("path", "").replace("\\", "/").lower() for a in d["materials"].get("audios", [])}
    es_mus = lambda t: t["type"] == "audio" and t["segments"] and all(
        "musica" in auds.get(s["material_id"], "") for s in t["segments"])
    d["tracks"] = [t for t in d["tracks"] if not es_mus(t)] + [t for t in d["tracks"] if es_mus(t)]


def sin_zoom_inicio(d):
    """Jeis 13-12: el video NO arranca con animación. Saca el «Zoom 2» que el kit pone en la primera toma del hook."""
    m = d["materials"]
    fuera = {a["id"] for a in m.get("material_animations", [])
             if any(x.get("name") == "Zoom 2" for x in a.get("animations", []))}
    if not fuera:
        return 0
    m["material_animations"] = [a for a in m["material_animations"] if a["id"] not in fuera]
    for t in d.get("tracks", []):
        for s in t.get("segments", []):
            s["extra_material_refs"] = [r for r in s.get("extra_material_refs", []) if r not in fuera]
    return len(fuera)


def retocar(p, op):
    d = json.load(open(p, encoding="utf-8"))
    if not os.path.exists(p + ".antes-ascent"):
        shutil.copy(p, p + ".antes-ascent")
    P = PRE["subtitulos"][op["subs"]]
    if op.get("fuente"):
        P = dict(P, fuente=op["fuente"])
    P = dict(P, **op.get("subs_extra", {}))      # --palabras N · --subs-y Y · --subs-escala S (copiar una referencia)
    r = {"subs": rearmar_subtitulos(d, P)}
    r["textos"] = estilo_textos(d, P, PRE["titulo_hook"]["fuente"])
    r["sfx_kit"] = cambiar_sfx_kit(d) if op["sfx"] else 0
    r["trans"] = transiciones(d, op["sfx"]) if op["trans"] else 0
    subir_voz(d)
    r["sin_inicio"] = sin_zoom_inicio(d)
    r["zoom"] = zoom(d) if op["zoom"] else 0
    musica_abajo(d)
    json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False)
    return r


def main():
    av = sys.argv[1:]
    args = [a for i, a in enumerate(av) if not a.startswith("--") and (i == 0 or av[i - 1] not in ("--subs", "--fuente"))]
    op = {"subs": "tiktok", "trans": "--sin-transiciones" not in av, "zoom": "--sin-zoom" not in av,
          "sfx": "--sin-sfx" not in av, "fuente": None}
    if "--subs" in av:
        op["subs"] = av[av.index("--subs") + 1]
    if "--subs-sombra" in av:
        op["subs"] = "normal"
    if "--fuente" in av:
        f = av[av.index("--fuente") + 1]
        op["fuente"] = {"tiktok": "TikTokSans-ExtraBold.ttf", "tiktok-bold": "TikTokSans-Bold.ttf",
                        "inter": "InterDisplay-Bold.ttf"}.get(f, f)
    extra = {}
    if "--palabras" in av:
        extra["palabras_max"] = int(av[av.index("--palabras") + 1])
    if "--subs-y" in av:
        extra["altura_y"] = float(av[av.index("--subs-y") + 1])
    if "--mayusculas" in av:
        extra["mayusculas"] = True
    if "--respetar-cortes" in av:
        extra["respetar_cortes"] = True
    if "--subs-escala" in av:
        extra["escala"] = float(av[av.index("--subs-escala") + 1])
    op["subs_extra"] = extra
    args = [a for i, a in enumerate(av) if not a.startswith("--") and (i == 0 or av[i - 1] not in
            ("--subs", "--fuente", "--palabras", "--subs-y", "--subs-escala"))]
    raiz = args[0]
    for dp, _, fs in os.walk(raiz):
        if "draft_content.json" in fs:
            r = retocar(os.path.join(dp, "draft_content.json"), op)
            print(f"ascent_estilo [{op['subs']}]: {os.path.relpath(dp, raiz)} · {r['subs']} subtítulos · {r['textos']} textos · "
                  f"{r['trans']} transiciones · {r['zoom']} zooms · {r['sfx_kit']} SFX cambiados · "
                  f"{r['sin_inicio']} animación de arranque sacada")


if __name__ == "__main__":
    main()
