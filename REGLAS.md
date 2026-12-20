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
- **Nivel medido, no a ojo:** la música queda unos 13 dB por debajo de la voz; va en la última pista.
- **Entrega a −14 LUFS.** CapCut exporta bajo (cerca de −23): cada MP4 exportado pasa por `entregar.py` y lo que se entrega es lo de `VOLUMEN OK`.

## 7. Entrega

- Cada archivo lleva el **código del guion** (por ejemplo `XX_S51_CBO6_G13_H1`). Con otro nombre la plataforma no lo reconoce. El número del documento manda.
- El código se lee del PDF o de la plataforma. Si no está, se pregunta; no se inventa.
- Al cliente van solo los finales revisados.
