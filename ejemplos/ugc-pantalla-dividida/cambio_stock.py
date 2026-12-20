"""EJEMPLO REAL de un retoque a medida. Para lo común alcanza con proyecto.py (cambiar-clip, subs-y).
Jeis 19-12: (1) el clip de «stock limitado» pasa a la mano que agarra el frasco del estante, en los 3 videos;
(2) los subtítulos del Hook 3, al medio (sobre la unión). Todo lo demás queda como él lo dejó.
  python -P cambio_stock.py "<carpeta del proyecto>" """
import glob, json, os, shutil, sys, time
P = sys.argv[1]
E = os.getcwd().replace("\\", "/")
NUEVO, SRC = E + "/aroll/B2 stock estante.mp4", 1_750_000
shutil.copytree(P, f"{E}/_respaldo-G20-{time.strftime('%d-%H%M%S')}")
for f in [P + "/draft_content.json"] + glob.glob(P + "/Timelines/*/draft_content.json"):
    d = json.load(open(f, encoding="utf-8"))
    viejos = {m["id"] for m in d["materials"]["videos"] if os.path.basename(m["path"]) == "B2 stock limitado.mp4"}
    usados = {s["material_id"] for t in d["tracks"] for s in t["segments"]} & viejos
    nc = ns = 0
    for m in d["materials"]["videos"]:
        if m["id"] in usados:
            m.update(path=NUEVO, material_name=os.path.basename(NUEVO), duration=10_005_000, width=720, height=1280)
    for t in d["tracks"]:
        for s in t["segments"]:
            if s["material_id"] in usados:
                s["source_timerange"]["start"] = SRC
                nc += 1
    b4 = {m["id"] for m in d["materials"]["videos"] if os.path.basename(m["path"]).startswith("B4 H3 arriba")}
    fin = max([s["target_timerange"]["start"] + s["target_timerange"]["duration"] for t in d["tracks"] for s in t["segments"]
               if s["material_id"] in b4 and s["target_timerange"]["start"] == 0] or [0])
    T = {m["id"] for m in d["materials"]["texts"] if m.get("type") == "subtitle"}
    for t in d["tracks"]:
        for s in t["segments"]:
            if s["material_id"] in T and s["target_timerange"]["start"] < fin - 50_000:
                s["clip"]["transform"]["y"] = 0.0
                ns += 1
    json.dump(d, open(f, "w", encoding="utf-8"), ensure_ascii=False)
    d = json.load(open(f, encoding="utf-8"))
    miss = [m["path"] for k in ("videos", "audios") for m in d["materials"][k] if m.get("path") and not os.path.exists(m["path"])]
    print(os.path.basename(os.path.dirname(f)), "· clip cambiado", nc, "· subs al medio", ns, "· faltan", miss)
