# Instalar el Editor IA Ascent

Lo sigue Claude paso a paso. No pidas claves ni tokens por el chat.

1. **El kit de edición de Ascent** tiene que estar instalado (carpeta `agencia-kit-edicion` en la carpeta personal, con `scripts/`, `fuentes-ascent/`, `sfx-ascent/`). Es el del paquete «SKILL EDICION ASCENT» que entrega Jeis. Sirve cualquier versión: lo que le falte a un kit viejo lo agrega sola la prueba del paso 4 (`poner_al_dia.py`). Si no hay kit, parar y pedírselo: esta skill no lo instala desde cero.
2. **CapCut** de escritorio instalado y abierto al menos una vez. **ffmpeg** en el PATH.
3. Solo si hace falta: copiar `local/rutas.ejemplo.json` a `local/rutas.json` y dejar únicamente lo que esta máquina tenga distinto (el kit en otra carpeta, una carpeta general de emojis de iPhone en PNG, una biblioteca de música). Borrar las líneas que no apliquen. Sin ese archivo la skill funciona igual con el kit en la carpeta personal: los emojis y la música salen de cada paquete «PARA EL EDITOR».
4. Probar con el Python del kit (en Windows `~/.venvs/agencia/Scripts/python.exe`, en Mac `~/.venvs/agencia/bin/python`): `python -P herramientas/probar.py`. Tiene que terminar en **LISTO PARA EDITAR**. Cada línea FALTA dice cómo arreglarla; las líneas AVISO no frenan. Mostrarle el resultado a la persona.
5. Solo para censura de tabaco: `pip install torch transformers opencv-python` en el entorno del kit (el detector baja un modelo la primera vez; conviene poner `hf_cache` en un disco con lugar).
6. Reglas propias de esta máquina o de este editor: en `local/REGLAS.md`.

Al terminar, decirle a la persona en 3 líneas que ya puede escribir `/editor-ia-ascent` (en un chat nuevo) y pasar la carpeta del video.

Actualizar: `git pull` dentro de la carpeta de la skill y volver a correr la prueba del paso 4.
