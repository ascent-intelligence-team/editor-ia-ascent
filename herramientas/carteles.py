"""Carteles como IMAGEN (PNG del tamaño del lienzo, transparente) con el emoji de iPhone. Estilos de Jeis (19-12):
  blanco   caja blanca, letra negra            ← el de siempre para carteles (MarcaA: NO azul)
  rojo     caja roja de oferta, letra blanca
  tiktok   caja roja de TikTok (#FE2C55), letra blanca TikTok Sans: «Semana 1», «Semana 2»
  check    cuadrito blanco, letra negra TikTok Sans y ✅ al lado: «como que él lo editó en TikTok»
Se ponen en el plan como b-roll «full» con "tapa": True (sin animación) y no pisan subtítulos ni la etiqueta del frasco.

  python -P carteles.py "Stock limitado" --estilo blanco --emoji 26a0 --y 270 --out carteles/stock.png
  (como módulo:  from carteles import cartel)
"""
import glob, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rutas
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1920
ESTILOS = {"blanco": ((255, 255, 255), (0, 0, 0), "Poppins-Bold.ttf"),
           "rojo": ((196, 28, 36), (255, 255, 255), "Poppins-Bold.ttf"),
           "tiktok": ((254, 44, 85), (255, 255, 255), "TikTokSans-ExtraBold.ttf"),
           "check": ((255, 255, 255), (0, 0, 0), "TikTokSans-ExtraBold.ttf")}


def emoji_png(cod, carpetas=()):
    """cod = «26a0» o el emoji mismo. Busca primero en las carpetas dadas (p. ej. «4 EMOJIS IPHONE» del paquete)."""
    if not cod[0].isascii():
        cod = f"{ord(cod[0]):x}"
    for d in [*carpetas, rutas.EMO]:
        f = glob.glob(f"{d}/{cod}*.png") if d else []
        if f:
            return f[0]
    raise SystemExit(f"PARADO: falta el emoji de iPhone {cod} (PNG). No se escribe como texto: CapCut lo dibuja de Android.")


def cartel(txt, out, estilo="blanco", emoji=None, y=240, tam=76, fuente=None, carpetas_emoji=(), sombra=True):
    """y = centro del cartel en píxeles desde arriba (lienzo 1080x1920). Devuelve la ruta del PNG."""
    fondo, letra, fnt = ESTILOS[estilo]
    if estilo == "check" and not emoji:
        emoji = "2705"
    try:
        ruta_f = rutas.fuente(fuente or fnt)
    except SystemExit:
        ruta_f = rutas.fuente("TikTokSans-ExtraBold.ttf")
    s = 2                                             # se dibuja al doble y se achica: bordes limpios
    f = ImageFont.truetype(ruta_f, tam * s)
    x0, _, x1, _ = f.getbbox(txt)
    _, a0, _, a1 = f.getbbox("H")
    lado = int(tam * 1.08) * s if emoji else 0
    pad, gap, alto = int(tam * .48) * s, (int(tam * .3) * s if emoji else 0), int(tam * 1.85) * s
    an = pad * 2 + (x1 - x0) + gap + lado
    im = Image.new("RGBA", (W * s, H * s), (0, 0, 0, 0))
    bx, by = (W * s - an) // 2, y * s - alto // 2
    if sombra:
        so = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(so).rounded_rectangle([bx, by + 8, bx + an, by + alto + 8], 22 * s, fill=(0, 0, 0, 90))
        im.alpha_composite(so.filter(ImageFilter.GaussianBlur(14)))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([bx, by, bx + an, by + alto], 22 * s, fill=fondo + (255,))
    d.text((bx + pad - x0, by + alto / 2 - (a0 + a1) / 2), txt, font=f, fill=letra)
    if emoji:
        e = Image.open(emoji_png(emoji, carpetas_emoji)).convert("RGBA").resize((lado, lado), Image.LANCZOS)
        im.alpha_composite(e, (bx + pad + (x1 - x0) + gap, by + (alto - lado) // 2))
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    im.resize((W, H), Image.LANCZOS).save(out)
    return out.replace("\\", "/")


def lista_check(renglones, carpeta, y0=250, paso=108, tam=50):
    """Enumeración que suma un renglón por vez («Hoja entera ✅», «Tripa larga ✅»…). Un PNG por renglón."""
    return [cartel(t, f"{carpeta}/check{k:02d}.png", "check", y=y0 + k * paso, tam=tam) for k, t in enumerate(renglones)]


def como_broll(png, start, end):
    return {"file": png, "kind": "full", "start": round(start, 3), "dur": round(end - start, 3), "scale": 1.0, "tx": 0.0, "ty": 0.0, "tapa": True}


if __name__ == "__main__":
    a = sys.argv[1:]
    op = lambda k, d=None: a[a.index(k) + 1] if k in a else d
    print(cartel(a[0], op("--out", "cartel.png"), op("--estilo", "blanco"), op("--emoji"), int(op("--y", 240)), int(op("--tam", 76)), op("--fuente")))
