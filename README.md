# editor-ia-ascent · Claude edita el video entero en CapCut

Skill de Claude Code de Ascent Intelligence. Con un mensaje («mandale con todo» + la carpeta PARA EL EDITOR), Claude arma el proyecto de CapCut completo como lo aprueba Jeis, corrige proyectos ya editados sin pisarlos, censura tabaco para Meta y deja lo exportado a −14 LUFS con su código.

- Lo que lee Claude: [SKILL.md](SKILL.md) y [REGLAS.md](REGLAS.md).
- Instalar en otra computadora: [INSTALAR.md](INSTALAR.md). Necesita el kit de edición de Ascent.
- Qué cambió: [CAMBIOS.md](CAMBIOS.md).

## Instalar con un mensaje

En Claude Code, pegar:

> Instalá la skill Editor IA de Ascent: cloná https://github.com/ascent-intelligence-team/editor-ia-ascent en ~/.claude/skills/editor-ia-ascent y seguí su INSTALAR.md paso a paso. No me pidas claves ni tokens por el chat.

## Se actualiza sola

Desde la 1.3.0 no hay que pedir nada: cada vez que escribís en Claude Code, la skill busca versión nueva, la baja y trabaja con ella.

Solo quien la instaló ANTES de la 1.3.0 tiene que pegar este mensaje una única vez:

> Actualizá la skill Editor IA de Ascent: hacé `git pull` en ~/.claude/skills/editor-ia-ascent y corré su prueba (`herramientas/probar.py`) con el Python del kit. Mostrame el resultado.

## Usar

Escribir `/editor-ia-ascent` y pasar la carpeta, o pedirlo con tus palabras: «editame este entero», «cambiá esta escena por otra», «los subtítulos al medio», «mirá que los volúmenes estén bien».
