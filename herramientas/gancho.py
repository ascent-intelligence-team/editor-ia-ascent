"""El gancho de Claude Code: la skill se actualiza y se acuerda SOLA, sin que nadie se lo pida al chat.

Claude Code lo corre por su cuenta (queda en ~/.claude/settings.json; lo ponen solos `probar.py` y `actualizar.py`):
  · cada vez que la persona manda un mensaje: busca versión nueva (como mucho cada 10 min) y la baja. Si la skill cambió
    desde que ESE chat la leyó, le avisa al chat que vuelva a leer SKILL.md y REGLAS.md antes de responder.
  · cuando el chat se resume (chat largo): le pide releer las reglas, para que no se olvide de las correcciones.
Solo habla en los chats que usan esta skill; en los demás no dice nada. Nunca frena el chat.

  python gancho.py --instalar   lo deja configurado (no toca otros ganchos)
  python gancho.py --quitar     lo saca
"""
import json, os, subprocess, sys, time

AQUI = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/")
sys.path.insert(0, AQUI)
import actualizar  # noqa: E402

SKILL, LOCAL = actualizar.SKILL, actualizar.LOCAL
NOMBRE = os.path.basename(SKILL)
SESIONES = LOCAL + "/sesiones"


def ajustes():
    return os.path.join(os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude"), "settings.json")


def comando():
    return '"%s" "%s"' % (sys.executable.replace("\\", "/"), AQUI + "/gancho.py")


def es_mio(h):
    c = str(h.get("command", "")).replace("\\", "/")
    return "gancho.py" in c and SKILL in c


def instalar(quitar=False):
    ruta = ajustes()
    try:
        cfg = json.load(open(ruta, encoding="utf-8")) if os.path.exists(ruta) else {}
    except Exception:  # noqa: BLE001  un settings.json roto no se toca
        print("gancho: no pude leer %s; no lo toco." % ruta)
        return 1
    antes = json.dumps(cfg.get("hooks", {}), sort_keys=True)
    ganchos = cfg.setdefault("hooks", {})
    for evento in ("UserPromptSubmit", "SessionStart"):
        grupos = []
        for g in ganchos.get(evento, []) or []:
            hs = [h for h in g.get("hooks", []) if not es_mio(h)]
            if hs:
                grupos.append(dict(g, hooks=hs))
        if not quitar:
            nuevo = {"hooks": [{"type": "command", "command": comando(), "timeout": 60}]}
            if evento == "SessionStart":
                nuevo["matcher"] = "compact"
            grupos.append(nuevo)
        if grupos:
            ganchos[evento] = grupos
        else:
            ganchos.pop(evento, None)
    if not ganchos:
        cfg.pop("hooks", None)
    if json.dumps(cfg.get("hooks", {}), sort_keys=True) == antes:
        return 0
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    json.dump(cfg, open(ruta + ".tmp", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    os.replace(ruta + ".tmp", ruta)
    print("gancho: %s en %s" % ("quitado" if quitar else "listo (la skill se actualiza sola)", ruta))
    return 0


def usa_la_skill(entrada, desde=0):
    """¿Este chat usó esta skill? (busca su nombre en la conversación, desde el byte `desde`). Devuelve (sí/no, hasta)."""
    t = entrada.get("transcript_path")
    if not t or not os.path.exists(t):
        return False, 0
    try:
        with open(t, "rb") as f:
            f.seek(desde)
            for linea in f:
                if NOMBRE.encode() in linea:
                    return True, 0
            return False, f.tell()
    except OSError:
        return False, desde


def decir(evento, texto):
    print(json.dumps({"hookSpecificOutput": {"hookEventName": evento, "additionalContext": texto}}, ensure_ascii=False))


def buscar_version():
    sello = LOCAL + "/ultima-busqueda.txt"
    if os.path.exists(sello) and time.time() - os.path.getmtime(sello) < 600:
        return ""
    try:
        r = subprocess.run([sys.executable, AQUI + "/actualizar.py", "--rapido"], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=50)
        return r.stdout
    except Exception:  # noqa: BLE001
        return ""


def leer(f):
    try:
        return open(f, encoding="utf-8").read().strip()
    except OSError:
        return ""


def al_mensaje(entrada):
    salida = buscar_version()
    v = actualizar.version()
    os.makedirs(SESIONES, exist_ok=True)
    marca = SESIONES + "/%s.txt" % "".join(ch for ch in str(entrada.get("session_id", "x")) if ch.isalnum() or ch in "-_")
    vista = leer(marca)
    escribir = lambda t: open(marca, "w", encoding="utf-8").write(t)
    if vista == v:
        return
    if vista.startswith("no:"):            # chat que todavía no usaba la skill: se mira solo lo nuevo de la conversación
        usa, hasta = usa_la_skill(entrada, int(vista[3:] or 0))
        escribir(v if usa else "no:%d" % hasta)
        return                             # si la empezó a usar recién, la acaba de leer: no hace falta avisar
    usa, hasta = usa_la_skill(entrada)
    if not usa:
        escribir("no:%d" % hasta)
        return
    escribir(v)
    nov = salida.split("ACTUALIZADA", 1)[1].split("Antes de seguir")[0].strip() if "ACTUALIZADA" in salida else ""
    decir("UserPromptSubmit",
          "[%s %s] La skill que usa este chat está en la versión %s%s. ANTES de responder: volvé a leer %s y %s (y %s si existe) "
          "y trabajá con esta versión; si es útil, contale a la persona en una línea qué cambió.%s"
          % (NOMBRE, v, v, "" if not vista else " (este chat había leído la %s)" % vista, SKILL + "/SKILL.md", SKILL + "/REGLAS.md",
             LOCAL + "/REGLAS.md", ("\nNovedades:\n" + nov[:1500]) if nov else ""))


def al_resumir(entrada):
    if usa_la_skill(entrada)[0]:
        decir("SessionStart", "[%s] Este chat se acaba de resumir y en el resumen se pierden las correcciones. ANTES de seguir: volvé a leer "
              "%s y %s (y %s si existe). Si hay un cambio esperando a que se cierre CapCut, comprobá si entró antes de decir que está hecho."
              % (NOMBRE, SKILL + "/SKILL.md", SKILL + "/REGLAS.md", LOCAL + "/REGLAS.md"))


def limpiar():
    try:
        for f in os.listdir(SESIONES):
            if time.time() - os.path.getmtime(SESIONES + "/" + f) > 30 * 86400:
                os.remove(SESIONES + "/" + f)
    except OSError:
        pass


def main():
    if "--instalar" in sys.argv:
        return instalar()
    if "--quitar" in sys.argv:
        return instalar(quitar=True)
    try:
        entrada = json.loads(sys.stdin.read() or "{}")
    except Exception:  # noqa: BLE001
        return 0
    try:
        ev = entrada.get("hook_event_name")
        if ev == "UserPromptSubmit":
            al_mensaje(entrada)
            limpiar()
        elif ev == "SessionStart" and entrada.get("source") == "compact":
            al_resumir(entrada)
    except Exception:  # noqa: BLE001  el gancho nunca frena el chat
        pass
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
