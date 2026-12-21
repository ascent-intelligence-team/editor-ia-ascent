# Cambios

Lo más nuevo arriba.

## 1.3.1 · 21-12-2026

- La actualización automática solo baja versiones del repositorio oficial de Ascent, y el aviso al chat es un texto fijo.

## 1.3.0 · 21-12-2026

- **Se actualiza sola.** Un gancho de Claude Code busca versión nueva cada vez que la persona escribe (como mucho cada 10 minutos), la baja y le avisa al chat que relea las reglas. Ya no hay que mandar el mensaje de actualizar. Quien tenía una versión anterior lo manda una última vez.
- Cuando un chat largo se resume, se le recuerda releer las reglas.

## 1.2.0 · 21-12-2026

Lo que Jeis corrigió en un video animado con voz en off, ya adentro de la herramienta:

- **Zooms siempre por debajo de los subtítulos y carteles.** El estilo ya los pone ahí; `proyecto.py estado` avisa si alguno quedó encima y `proyecto.py capas` lo acomoda.
- **Zooms en videos animados:** `proyecto.py zooms` pone «Lentes de zoom» (velocidad 6, intervalo 12) en los tramos que le digas, nunca desde el segundo 0.
- **Subtítulos en zona segura:** `estado` avisa los que quedaron tan abajo que la app los tapa al publicar, y `subs-y --clip` los sube plano por plano en las 3 líneas de tiempo.
- **Voz sin espacios:** `apretar_voz.py` acorta los silencios sin comerse palabras.
- Reglas nuevas en REGLAS §3, §4 y §6 (también: etiquetas de oferta en rojo puro).

## 1.1.1 · 21-12-2026

- **Alcanza con el mensaje**: la prueba pone al día sola el kit instalado (`poner_al_dia.py`): le agrega el script de volumen y el de voz en off si no los trae, y corrige las rutas de otra computadora que venían en los primeros paquetes. Ya no hace falta pedir un paquete nuevo.

## 1.1.0 · 20-12-2026

- **Funciona con el kit que ya tienen los editores**: el estilo Ascent al día y el alineador de palabras ahora viajan dentro de la skill (`herramientas/kit_ascent/`), porque el kit instalado puede traer una versión más vieja.
- `probar.py`: autochequeo de la computadora; dice qué falta y cómo arreglarlo.
- Emojis y música ya no son obligatorios en la instalación: salen de cada paquete.

## 1.0.0 · 20-12-2026

- Primera versión. Junta cómo trabaja el Editor IA después de las correcciones de Jeis del 13 al 19-12 (MarcaA G20/G22/G23, MarcaB G93/G95/G96).
- `proyecto.py`: retocar un proyecto de CapCut ya editado sin reinstalarlo (estado, cambiar-clip, subs-y, sacar-texto, estilo-texto, trasplantar, esperar).
- `carteles.py`: carteles como imagen en los estilos aprobados (blanco, rojo, TikTok, check verde) con emoji de iPhone.
- `censurar.py`, `rellenar.py`, `capa_mascara.py`: censura de tabaco para Meta, con «tabaquería» incluida y la máscara en su propia capa.
- `entregar.py`: −14 LUFS y nombre con el código del guion.
- `rutas.py`: ninguna ruta fija; cada máquina pone las suyas en `local/rutas.json`.
