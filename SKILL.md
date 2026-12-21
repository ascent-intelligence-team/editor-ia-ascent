---
name: editor-ia-ascent
description: Editor IA de Ascent (v1.3.0 · 21-12-2026) - Claude edita el video ENTERO en CapCut como lo aprueba Jeis y lo deja listo para exportar. Usar SIEMPRE que pidan «mandale con todo», «editalo vos», «dejalo listo para exportar», editar una carpeta «PARA EL EDITOR» de punta a punta, clonar una referencia, corregir un proyecto de CapCut que la persona YA editó (cambiar una escena o un clip, rehacer o mover subtítulos, subirlos a la zona segura, poner zooms o bajarlos debajo de los textos, carteles, cuadritos de TikTok, música, riser), censurar tabaco para Meta (pip en la palabra, máscara en el puro), o revisar el volumen y renombrar lo exportado para subirlo. Se activa con /editor-ia-ascent o sola. No es para el editor que solo quiere el proyecto base del kit (eso es edicion-ascent).
---

# Editor IA Ascent

Se llama con **`/editor-ia-ascent`** o sola. Empezá cada respuesta con 🦜, en español, corta (3 a 5 líneas). La persona es editor, no programador: nada de jerga, y una cosa por vez.

Antes de tocar nada, leé **[REGLAS.md](REGLAS.md)** entera (son las correcciones de Jeis; cada una costó un video rehecho) y, si existe, `local/REGLAS.md` (las de esta máquina).

`PY` = `python -P` del entorno del kit · `H` = la carpeta `herramientas/` de esta skill · `K` = `scripts/` del kit.
Primer paso siempre: `PY H/probar.py`. Tiene que terminar en «LISTO PARA EDITAR»; si dice FALTA, se resuelve con [INSTALAR.md](INSTALAR.md) antes de seguir. (`PY` es el que muestra `python -P H/rutas.py` en la línea «python».)

## Qué te pidieron (elegí UNO)

| Te dicen | Vas a |
|---|---|
| «mandale con todo», «editalo vos», pasan la carpeta PARA EL EDITOR | **A. Editar de cero** |
| una corrección sobre un proyecto que ya abrieron en CapCut | **B. Retocar en el lugar** |
| «ya exporté», «mirá los volúmenes», «renombralos» | **C. Entregar** |
| hay tabaco (puros, tabaquería…) | además, **D. Censura** |

## A. Editar de cero

1. **Entender.** Leé el guion entero con sus Notas para el editor, `LEEME`/`ORDEN.txt` del paquete y mirá la REFERENCIA (`PY K/leer_referencia.py "<ref.mp4>"` deja hojas de planos). Si piden clonar la referencia, es un clon de verdad: mismo orden de planos, mismo tipo de texto.
2. **Carpeta de trabajo** en el disco con lugar (nunca dentro del paquete del cliente): ahí van `paquete/` (copia o enlace), `aroll/`, `carteles/`, `EDICION/`.
3. **Voz en off:** si viene con espacios, primero `PY H/apretar_voz.py <voz> <salida.wav>` (ritmo TikTok, sin comerse palabras) y se trabaja con esa.
   **Palabras con tiempos:** `PY H/transcribir.py "<carpeta de trabajo>"` → `palabras.json`. Leé lo que dice cada clip: si la generación dijo otra cosa que el guion, se avisa, no se tapa.
4. **Armador.** Copiá el ejemplo más parecido de `ejemplos/` a la carpeta de trabajo y adaptalo (se corre parado en esa carpeta):
   - `ugc-pantalla-dividida/armar.py`: persona a cámara + b-roll, hooks con pantalla dividida, carteles, 3 líneas de tiempo completas.
   - `clon-con-censura/armar.py`: clon de referencia con voz en off, web real, censura de tabaco.
   Los dos cargan `H/base.py` (cortes por voz, subtítulos con tiempos reales, música medida contra la voz).
5. **Hoja de control antes de instalar:** `PY H/hoja_plan.py <plan.json> <salida.jpg>` y MIRALA: cada plano con su frase, ningún cartel sobre un subtítulo ni sobre la etiqueta del producto, segundo 0 sin animación, y **ningún subtítulo abajo de todo** (zona segura, REGLAS §4).
6. **Estilo y líneas de tiempo:** `H/kit_ascent/ascent_estilo.py` (subtítulos, transiciones, SFX; es la versión al día que viaja con la skill, no la del kit) y `hooks_en_proyecto.py … --con-cuerpo`: cuando editás vos, las 3 líneas de tiempo van COMPLETAS (hook + cuerpo). Los ejemplos ya lo hacen.
7. **Instalar** con CapCut CERRADO: `PY K/instalar_capcut_mac.py "<EDICION/capcut>" --sin-revision` (sirve en Windows y Mac). Nombre nuevo siempre; nunca encima de un proyecto existente.
8. **Zooms** (videos animados o si los piden): `PY H/proyecto.py zooms "<nombre>" --tramos "4.5-11.9,13-20" --timeline 1`, una vez por línea de tiempo con SUS tiempos; nunca desde el segundo 0. Quedan debajo de los textos.
9. **Comprobar** con `PY H/proyecto.py estado "<nombre>"`: 3 líneas de tiempo, 0 refs rotas, 0 archivos que faltan y **ningún «OJO»** (zoom encima de los textos → `capas`; subtítulos debajo de la zona segura → `subs-y --clip`). Recién ahí avisás.
10. **Avisar**: nombre del proyecto, duración de cada video, qué mirar a ojo y las dudas reales (un precio que no está en la web, un producto agotado). La persona mira y exporta; vos no exportás.

## B. Retocar en el lugar (lo que más se rompe)

La persona ya editó el proyecto: **no se reinstala**. Orden fijo:

1. `PY H/proyecto.py estado "<nombre>"` para ver SUS pistas y tiempos.
2. **CapCut cerrado del todo.** No lo cerrás vos: se lo pedís. Si está abierto, decí en la primera línea y en negrita que **el cambio todavía NO está en su proyecto**, y dejá esperando en segundo plano `PY H/proyecto.py esperar && <el comando>`.
3. Probá primero en una COPIA del proyecto (pasás la ruta de la copia en vez del nombre) y mirá el resultado.
4. Aplicá en el real. Cada comando hace su respaldo solo.
   - cambiar una escena: `cambiar-clip --viejo "<archivo>" --nuevo <clip> --desde <seg>` (elegí el clip mirando una hoja de contactos del banco de la marca; el recorte y la duración del plano no cambian)
   - subtítulos al medio (pantalla dividida): `subs-y --y 0 --desde 0 --hasta <fin del hook> --timeline 3`
   - subtítulos muy abajo (no se leen al publicar): `subs-y --y 0.55 --clip "05"` sube los que caen sobre ese clip, en las 3 líneas de tiempo; se elige la altura mirando el plano (arriba del frasco o de la cabeza)
   - zoom encima de los subtítulos: `capas` · agregar zooms: `zooms --tramos "4.5-11.9" --timeline 1`
   - sacar una palabra de pantalla: `sacar-texto "TABAQUERÍAS"`
   - texto sin borde negro, en Inter Display: `estilo-texto --textos "Hoja Entera" --fuente InterDisplay-Bold.ttf --sin-borde --sombra`
   - carteles, cuadritos, música, riser o subtítulos NUEVOS: se arman con el kit en un borrador «donante» ubicado en SUS tiempos (`tiempos_de`, `pedazos_de_voz`, `en_su_linea` de `proyecto.py`) y se traen con `trasplantar --donante <carpeta> [--audio] [--textos "…"] [--subs --sacar-subs] [--videos "/carteles/"]`. Ejemplos reales: `ejemplos/clon-con-censura/retocar_g9*.py`.
   - carteles que son imagen: se regenera el PNG en el mismo archivo (`PY H/carteles.py`), sin tocar el proyecto.
5. `estado` otra vez sobre el real y contá qué cambió y dónde. Decí que no lo viste renderizado.

## C. Entregar

`PY H/entregar.py "<carpeta EXPORTS>" G93=CODIGO_H1 G95=CODIGO_H1 --abrir` → todo a -14 LUFS en `VOLUMEN OK` y con el código del guion (la plataforma no reconoce otro nombre). El código sale del PDF o de la plataforma, nunca inventado. No se sube nada al Drive del cliente: lo sube la persona.

## D. Censura de tabaco (Meta)

`PY H/censurar.py <clip.mp4> …` (pip en la palabra + cajas del puro) → `PY H/rellenar.py <clip>` (cuadros donde el detector lo perdió) → `PY H/capa_mascara.py <clip>` (deja `_pip/` = original con pip y `_mascara/` = difuminado solo, con transparencia, para su propia capa). Tarda: corré en segundo plano y avisá cuánto. Detalle en REGLAS §5.

## Si algo falla

Mostrá la línea `PARADO:` o el error tal cual. No lo «resuelvas» renderizando un MP4 por tu cuenta ni escribiendo el JSON del proyecto a mano fuera de estas herramientas.
