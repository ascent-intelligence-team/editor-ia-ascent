# Reglas del Editor IA · lo que Jeis corrigió, para no repetirlo

Cada regla viene de una corrección real. Si una regla choca con el guion o con lo que la persona pide hoy, manda la persona; avisá el choque en una línea.

## 1. Cómo se trabaja con la persona

- Español, corto, empezando con 🦜. Primero lo que pasó, después el detalle.
- **Se cambia SOLO lo que pidió.** «El resto joya» significa que el resto no se toca. Si ves otro problema, lo decís en una línea y no lo arreglás por tu cuenta.
- **Lo aprobado no se rehace.** Lo que ya editó a mano es suyo.
- **Nunca «listo» sin comprobar.** Después de cada cambio se lee el proyecto de nuevo (`proyecto.py estado`) y se cuenta qué entró. Lo que no viste renderizado, se dice: «lo comprobé en el archivo, no lo vi en CapCut».
- **Un cambio que quedó esperando no es un cambio hecho.** Si CapCut estaba abierto y dejaste el cambio en espera, la primera línea dice en negrita que todavía NO está en su proyecto. (19-12: «bro no cambiaste la escena que te pedí»: el cambio estaba esperando y el mensaje sonaba a terminado.)
- Si tarda, decí por qué y cuánto falta antes de que pregunte. Lo largo va en segundo plano.
- Dudas reales del contenido se avisan, no se tapan: un «10 % OFF» que no está en la web, un producto que figura agotado, una palabra que la voz generada dice mal.
- Nada va al cliente ni a su Drive sin el sí de la persona. Ella exporta y ella sube.

## 2. CapCut

- **Cerrado del todo** antes de instalar o escribir un proyecto (cerrar el proyecto no alcanza). Con CapCut abierto, su guardado automático pisa lo que escribiste. No lo cerrás vos: lo pedís.
- **Respaldo** de la carpeta del proyecto antes de escribir. Las herramientas lo hacen solas.
- **Nunca reinstalar encima** de un proyecto que la persona editó. Se retoca adentro (SKILL §B). Señal de que lo editó: el proyecto se guardó después de la instalación o tiene pistas distintas a tu borrador.
- Un proyecto tiene el `draft_content.json` de la raíz y uno por línea de tiempo en `Timelines/<id>/`: se escriben todos, o al reabrir vuelve lo viejo.
- Claude no exporta. La persona exporta (480p o lo que use, H.264, mp4, 30 fps).
- El nombre del proyecto lleva marca, guion y fecha («MarcaA ARG G20 14-12»).

## 3. Armado

- **Cuando editás vos el video entero, las 3 líneas de tiempo van COMPLETAS** (hook + cuerpo): la persona solo mira y exporta. (Solo cuando el cuerpo lo va a pulir un editor, la 02 y la 03 llevan solo el hook.)
- **Nada de animación ni efecto en el segundo 0.** El zoom suave arranca después, nunca al inicio.
- **El zoom va SIEMPRE por debajo de los subtítulos y los carteles**: la pista del efecto queda entre el video y los textos. Por encima, el zoom agranda y mueve también las letras. Se mira en las 3 líneas de tiempo (en los hooks 2 y 3 suele quedar arriba): `proyecto.py estado` lo avisa y `proyecto.py capas` lo acomoda. (21-12: «los zooms no pueden estar por encima de los subtítulos, siempre por abajo».)
- **En videos animados (3D), jugar con zooms.** «Lentes de zoom» con velocidad 6 e intervalo 12, en tramos que cubren varias escenas seguidas; el primero arranca desde el segundo plano, no en el primero. Se ponen con `proyecto.py zooms`. (21-12: «usa zooms, juega con zooms, la mayoría de veces para los animados aporta».)
- **Voz sola abajo, clips sueltos arriba.** Nunca un video ya pegado a su audio: siempre hay un corte que la persona corrige a mano.
- **Clip hablado tapado por otra imagen:** su voz va como audio aparte, recortada igual y al mismo nivel que el resto.
- **Pantalla dividida = dos clips separados**, cada uno entero con el recorte puesto en CapCut (no recortado con ffmpeg), para poder reacomodarlos. El recorte no corta la tapa ni la etiqueta del frasco.
- **Plano por frase:** cada plano dura lo que dura su frase y muestra lo que esa frase dice. Los cortes se anclan a la palabra con tiempos medidos, no a ojo.
- **Velocidad:** si la referencia va más rápido, se acelera todo parejo (en el G20, ×1,18 para quedar bajo los 15 s).
- **Transiciones** entre partes (Burn, Camera Glow, Barrido de destello) cada una con su swoosh. Para que el estilo las ponga, los clips hablados tienen que estar en una carpeta llamada `aroll`.
- **Riser al arranque** cuando lo pide: el «Hyper Jump Build Up» del kit, cortado para que termine justo en el primer corte.
- **Un plano de producto flojo o generado que se nota** se cambia por material real o del banco de la marca que se vea pro. Se elige mirando una hoja de contactos, no por el nombre del archivo.
- Cuando el pedido es **clonar una referencia**, es un clon de verdad: mismo orden, mismo tipo de plano, mismo tipo de texto.

## 4. Textos en pantalla

- **Subtítulos cortados por sentido**, sin coma ni punto, en minúscula en el estilo TikTok (caja blanca, letra negra, TikTok Sans). Hasta 5 palabras si la referencia lo hace; no se corta en «y», «la», «de».
- **Si la persona recortó o movió la voz, los subtítulos se rehacen sobre SU línea de tiempo** (cada palabra se ubica en el pedazo de voz donde quedó). Nunca se reusan los tiempos viejos.
- **En pantalla dividida el subtítulo va al medio**, sobre la unión de las dos mitades (y = 0), no abajo. Cuando entra el cuerpo vuelve a su altura normal (−0,46).
- **Subtítulos en zona segura: nunca abajo de todo**, ni siquiera para esquivar el producto. Al publicar el anuncio, los botones y el texto de la app tapan esa franja y no se leen. Si el producto ocupa el medio, el subtítulo SUBE (arriba del frasco o de la cabeza), no baja. Guía: altura y entre −0,32 y +0,64; por debajo de −0,5 no va nada que haya que leer, tampoco el precio ni las cuotas del cierre. Mirá varios cuadros del mismo plano: el frasco se mueve y puede quedar debajo del texto. `proyecto.py estado` avisa cuáles quedaron bajos y `subs-y --clip` los mueve plano por plano. (21-12: «si quedan así de abajo, nunca se van a leer cuando se publique el anuncio».)
- **Etiquetas de oferta** («2X1», «STOCK · 80 % VENDIDO»): fondo rojo puro `#FF0000` y letra blanca, como texto editable de CapCut. Ni negro ni rojo suave o rosado.
- **Carteles: fondo blanco, letra negra.** El azul marino no, aunque la referencia lo traiga. El rojo de oferta sí.
- **Cartelito de sección** («Semana 1», «Semana 2»): caja roja de TikTok, letra blanca, cada uno hasta que entra el siguiente.
- **Cuadrito orgánico:** caja blanca, letra negra TikTok Sans y el ✅ verde de iPhone al lado, como hecho en TikTok. Va en lo importante (desafío, precio, descuento). Una enumeración se arma como lista que suma un renglón por vez.
- **Texto suelto tipo placa:** sin borde negro, en Inter Display blanco con sombra suave.
- **Palabra con brillo de color:** brillo chico y sin borde, o se lee como una mancha.
- **Emojis siempre de iPhone, como imagen PNG.** Escritos como texto, CapCut los dibuja de Android. Como el cartel es una imagen, avisá que ese texto no se edita en CapCut.
- **Nada tapa nada:** un cartel no pisa al subtítulo ni a la cara ni a la tapa o etiqueta del producto. Se mira en la hoja de control antes de instalar.
- Fuentes permitidas: TikTok Sans, Inter Display y Poppins para carteles.

## 5. Tabaco (anuncios de Meta)

- **Pip** sobre cada palabra del rubro en la voz: puro, puros, picadura, tabaco, cigarro, habano, nicotina, **tabaquería, tabaquerías**. No se reescribe el guion ni se regraba la voz.
- **Esas palabras no aparecen escritas**: se saltean en los subtítulos y no van en carteles.
- **Máscara** (difuminado) sobre todo puro a la vista, y va en SU PROPIA capa, encima del clip, para que la persona elija dónde dejarla. Una máscara que se despega es peor que no ponerla: mirá la hoja de control de cajas.
- Nada encendido, sin humo ni ceniza.
- Se comprueba volviendo a transcribir el clip con pip: la palabra ya no se entiende.
- La detección en CPU es lenta. `CENSURA_PASO=16` es el punto rápido; avisá cuánto tarda.

## 6. Audio

- **Música de la biblioteca de la marca**, nunca generada, y con el tono del producto (un producto elegante lleva música elegante).
- **Voz en off sin espacios, ritmo TikTok, y sin comerse palabras.** Los silencios largos se acortan con `apretar_voz.py` (corta por energía, no por los tiempos de la transcripción) y después se vuelve a transcribir la voz ya apretada y se compara con el guion palabra por palabra.
- **Nivel medido, no a ojo:** la música queda unos 13 dB por debajo de la voz; va en la última pista.
- **Entrega a −14 LUFS.** CapCut exporta bajo (cerca de −23): cada MP4 exportado pasa por `entregar.py` y lo que se entrega es lo de `VOLUMEN OK`.

## 7. Entrega

- Cada archivo lleva el **código del guion** (por ejemplo `XX_S51_CBO6_G13_H1`). Con otro nombre la plataforma no lo reconoce. El número del documento manda.
- El código se lee del PDF o de la plataforma. Si no está, se pregunta; no se inventa.
- Al cliente van solo los finales revisados.
