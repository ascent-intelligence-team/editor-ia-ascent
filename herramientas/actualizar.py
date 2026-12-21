"""Actualizador: baja la versión nueva de la skill SIN perder lo tuyo. Lo corre solo el gancho (gancho.py); no hace falta pedirlo.

  python -P actualizar.py            busca y aplica la versión nueva
  python -P actualizar.py --rapido   lo mismo, como mucho una vez cada 10 minutos
  python -P actualizar.py --ver      solo dice si hay versión nueva, sin tocar nada

Lo tuyo vive en local/ (rutas.json, REGLAS.md) y una actualización nunca lo toca. Si editaste un archivo de la skill,
queda una copia en local/respaldo/<fecha>/ antes de actualizar.
"""
import json, os, re, shutil, subprocess, sys, time

AQUI = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/")
SKILL = os.path.dirname(AQUI)
LOCAL = SKILL + "/local"


OFICIAL = "github.com/ascent-intelligence-team/editor-ia-ascent"      # solo se actualiza desde acá


def version():
    try:
        return open(SKILL + "/VERSION", encoding="utf-8").read().strip()
    except OSError:
        return "?"


def mantenedor():
    try:
        return bool(json.load(open(LOCAL + "/rutas.json", encoding="utf-8")).get("mantenedor"))
    except Exception:  # noqa: BLE001
        return False


def git(*a, t=40):
    try:
        return subprocess.run(["git", "-C", SKILL] + list(a), capture_output=True, text=True, timeout=t, encoding="utf-8", errors="replace")
    except (OSError, subprocess.TimeoutExpired) as e:
        return subprocess.CompletedProcess(a, 1, "", str(e))


def numero(v):
    return tuple(int(x) for x in re.findall(r"\d+", v)[:3]) or (0,)


def novedades(desde):
    try:
        texto = open(SKILL + "/CAMBIOS.md", encoding="utf-8").read()
    except OSError:
        return ""
    return "\n\n".join("## " + b.strip() for b in re.split(r"(?m)^## ", texto)[1:] if numero(b.split("\n", 1)[0]) > numero(desde))


def main(args):
    os.makedirs(LOCAL, exist_ok=True)
    sello = LOCAL + "/ultima-busqueda.txt"
    v0 = version()
    if "--rapido" in args and os.path.exists(sello) and time.time() - os.path.getmtime(sello) < 600:
        print(f"editor-ia-ascent {v0} (ya se buscó versión nueva hace {(time.time() - os.path.getmtime(sello)) / 60:.0f} min)")
        return 0
    if not os.path.exists(SKILL + "/.git") or not shutil.which("git"):
        print(f"editor-ia-ascent {v0}: la skill no vino de GitHub, no se actualiza sola.")
        return 0
    url = git("remote", "get-url", "origin").stdout.strip().lower().removesuffix(".git").rstrip("/")
    if os.environ.get("ASCENT_SKILL_ORIGEN", OFICIAL) != url.split("://")[-1].split("@")[-1].replace("github.com:", "github.com/"):
        print(f"editor-ia-ascent {v0}: el origen no es el repositorio oficial de Ascent; no se actualiza sola.")
        return 0
    if git("fetch", "-q", "origin", t=30).returncode != 0:
        print(f"editor-ia-ascent {v0}: no pude buscar versión nueva (sin conexión). Sigo con esta.")
        return 0
    open(sello, "w", encoding="utf-8").write(time.strftime("%Y-%m-%d %H:%M"))
    rama = git("rev-parse", "--abbrev-ref", "HEAD").stdout.strip() or "main"
    arriba = "origin/" + rama
    detras = int(git("rev-list", "--count", f"HEAD..{arriba}").stdout.strip() or 0)
    delante = int(git("rev-list", "--count", f"{arriba}..HEAD").stdout.strip() or 0)
    sucios = [l[3:].strip().strip('"') for l in git("status", "--porcelain", "--untracked-files=no").stdout.splitlines() if l.strip()]
    if detras == 0:
        print(f"editor-ia-ascent {v0}: al día.")
        return 0
    if "--ver" in args:
        print(f"HAY VERSIÓN NUEVA ({detras} cambios). Para aplicarla: actualizar.py")
        return 0
    if mantenedor():
        if sucios or delante:
            print(f"MANTENEDOR: hay cambios locales sin publicar ({len(sucios)} archivos, {delante} commits). No toco nada.")
            return 0
        git("merge", "--ff-only", "-q", arriba)
    else:
        respaldo = LOCAL + "/respaldo/" + time.strftime("%Y-%m-%d_%H%M")
        if sucios:                                   # la persona editó archivos de la skill: copia aparte antes de tocar nada
            for rel in sucios:
                if os.path.isfile(SKILL + "/" + rel):
                    os.makedirs(os.path.dirname(respaldo + "/" + rel), exist_ok=True)
                    shutil.copy2(SKILL + "/" + rel, respaldo + "/" + rel)
            git("stash", "push", "-q")
        if delante:
            os.makedirs(respaldo, exist_ok=True)
            open(respaldo + "/commits-locales.patch", "w", encoding="utf-8").write(git("format-patch", "--stdout", f"{arriba}..HEAD").stdout)
            git("reset", "--hard", "-q", arriba)
        elif git("merge", "--ff-only", "-q", arriba).returncode != 0:
            git("reset", "--hard", "-q", arriba)
        pisados = False
        if sucios and git("stash", "pop", "-q").returncode != 0:      # lo tuyo choca con la versión nueva: gana la nueva
            git("reset", "--hard", "-q")
            git("stash", "drop", "-q")
            pisados = True
        if sucios or delante:
            print(f"TUS CAMBIOS a {', '.join(sucios) or 'la skill'} quedaron guardados en {respaldo}")
            print("  " + ("La versión nueva los reemplazó: si los querés, pasalos a local/REGLAS.md o pedile a Jeis que los sume."
                          if pisados or delante else "Se volvieron a aplicar encima de la versión nueva."))
    v1 = version()
    print(f"ACTUALIZADA: {v0} → {v1}")
    n = novedades(v0)
    if n:
        print(n)
    print("\nAntes de seguir, volver a leer SKILL.md y REGLAS.md (cambiaron).")
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:                                             # el gancho queda puesto en cada máquina
        sys.path.insert(0, AQUI)
        import gancho
        gancho.instalar()
    except Exception:  # noqa: BLE001
        pass
    sys.exit(main(sys.argv[1:]))
