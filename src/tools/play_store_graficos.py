# Arma los gráficos de la ficha de Google Play de SON Técnico:
#   - portada 1024x500 (gráfico de funciones)
#   - capturas de teléfono 1080x1920 (Play no acepta más de 2:1, y las capturas originales son 975x2110)
# Uso (desde la raíz del repo):  python src/tools/play_store_graficos.py
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

RAIZ = Path(__file__).resolve().parents[2]
FUENTES = RAIZ / 'src' / 'son_tecnico' / 'assets' / 'fonts'
CAPTURAS = RAIZ / 'assets' / 'RECURSOS' / 'video-tutorial' / 'assets' / 'capturas'
SALIDA = RAIZ / 'assets' / 'play-store'

CANVAS = (244, 244, 244)      # #F4F4F4
TINTA = (46, 46, 46)          # #2E2E2E
CORAL = (255, 97, 71)         # #FF6147
BLANCO = (255, 255, 255)
GRIS = (110, 110, 110)        # #6E6E6E


def fuente(nombre, tamano):
    return ImageFont.truetype(str(FUENTES / nombre), tamano)


def esquinas(imagen, radio):
    mascara = Image.new('L', imagen.size, 0)
    ImageDraw.Draw(mascara).rounded_rectangle((0, 0, imagen.width - 1, imagen.height - 1), radio, fill=255)
    salida = Image.new('RGBA', imagen.size, (0, 0, 0, 0))
    salida.paste(imagen, (0, 0), mascara)
    return salida


def sombra(lienzo, caja, radio, opacidad=26, desenfoque=36, desplazamiento=14):
    capa = Image.new('RGBA', lienzo.size, (0, 0, 0, 0))
    x0, y0, x1, y1 = caja
    ImageDraw.Draw(capa).rounded_rectangle((x0, y0 + desplazamiento, x1, y1 + desplazamiento), radio, fill=(0, 0, 0, opacidad))
    lienzo.alpha_composite(capa.filter(ImageFilter.GaussianBlur(desenfoque)))


def texto_mixto(dibujo, x, y, partes, tamano, color, tracking=-1):
    """Dibuja una línea con tramos en Regular y en Bold (contraste de peso del titular)."""
    for texto, negrita in partes:
        letra = fuente('PlusJakartaSans-Bold.ttf' if negrita else 'PlusJakartaSans-Regular.ttf', tamano)
        for caracter in texto:
            dibujo.text((x, y), caracter, font=letra, fill=color)
            x += letra.getlength(caracter) + tracking
    return x


def ancho_mixto(partes, tamano, tracking=-1):
    total = 0
    for texto, negrita in partes:
        letra = fuente('PlusJakartaSans-Bold.ttf' if negrita else 'PlusJakartaSans-Regular.ttf', tamano)
        total += sum(letra.getlength(c) + tracking for c in texto)
    return total


def eyebrow(dibujo, centro_x, y, texto, tamano=30):
    letra = fuente('Inter-SemiBold.ttf', tamano)
    tracking = 3
    ancho = sum(letra.getlength(c) + tracking for c in texto) - tracking
    alto = tamano + 28
    x0 = centro_x - ancho / 2 - 28
    dibujo.rounded_rectangle((x0, y, x0 + ancho + 56, y + alto), alto / 2, fill=(255, 225, 220))  # coral al 12% sobre #F4F4F4
    x = x0 + 28
    for caracter in texto:
        dibujo.text((x, y + 12), caracter, font=letra, fill=CORAL)
        x += letra.getlength(caracter) + tracking


def captura(archivo, lineas, nombre):
    lienzo = Image.new('RGBA', (1080, 1920), CANVAS + (255,))
    dibujo = ImageDraw.Draw(lienzo)
    eyebrow(dibujo, 540, 96, 'SON TÉCNICO')
    y = 196
    for partes in lineas:
        ancho = ancho_mixto(partes, 64)
        texto_mixto(dibujo, 540 - ancho / 2, y, partes, 64, TINTA)
        y += 82
    pantalla = Image.open(CAPTURAS / archivo).convert('RGB')
    alto_disponible = 1920 - (y + 56) - 0
    escala = 760 / pantalla.width
    pantalla = pantalla.resize((760, round(pantalla.height * escala)), Image.LANCZOS)
    # Se ve la parte de arriba del teléfono; abajo queda cortada por el borde, como un celular que asoma.
    pantalla = pantalla.crop((0, 0, 760, min(pantalla.height, alto_disponible + 60)))
    x0, y0 = (1080 - 760) // 2, y + 56
    marco = Image.new('RGB', (760 + 24, pantalla.height + 24), TINTA)
    marco.paste(pantalla, (12, 12))
    marco = esquinas(marco, 56)
    sombra(lienzo, (x0 - 12, y0 - 12, x0 + 772, y0 + marco.height), 56)
    lienzo.alpha_composite(marco, (x0 - 12, y0 - 12))
    lienzo.convert('RGB').save(SALIDA / nombre, optimize=True)


def portada():
    lienzo = Image.new('RGBA', (1024, 500), TINTA + (255,))
    dibujo = ImageDraw.Draw(lienzo)
    # Curva orgánica coral detrás del teléfono.
    dibujo.ellipse((640, 70, 1180, 610), fill=(255, 97, 71, 255))
    logo = Image.open(RAIZ / 'src' / 'backend' / 'presentacion' / 'logo-blanco.png').convert('RGBA')
    logo.thumbnail((190, 60), Image.LANCZOS)
    lienzo.alpha_composite(logo, (64, 64))
    y = 176
    for partes in ([('Toda la operación', False)], [('en el bolsillo', True)], [('del técnico', True)]):
        texto_mixto(dibujo, 64, y, partes, 50, BLANCO, tracking=-1)
        y += 62
    letra = fuente('Inter-Medium.ttf', 22)
    dibujo.text((66, y + 22), 'Órdenes · Checklist · Fotos · Firmas', font=letra, fill=(179, 179, 179))
    pantalla = Image.open(CAPTURAS / 'a03-jornada.png').convert('RGB')
    pantalla = pantalla.resize((300, round(pantalla.height * 300 / pantalla.width)), Image.LANCZOS).crop((0, 0, 300, 470))
    marco = Image.new('RGB', (316, 486), (20, 20, 20))
    marco.paste(pantalla, (8, 8))
    marco = esquinas(marco, 36)
    sombra(lienzo, (670, 60, 986, 546), 36, opacidad=90, desenfoque=24, desplazamiento=10)
    lienzo.alpha_composite(marco, (670, 60))
    lienzo.convert('RGB').save(SALIDA / 'portada-1024x500.png', optimize=True)


if __name__ == '__main__':
    SALIDA.mkdir(parents=True, exist_ok=True)
    portada()
    captura('a03-jornada.png', [[('Tu jornada,', False)], [('de un vistazo', True)]], 'captura-1-jornada.png')
    captura('a04-orden.png', [[('Cada orden', False)], [('con ruta y horario', True)]], 'captura-2-orden.png')
    captura('a08-check-completo.png', [[('Checklist y', False)], [('check-in con GPS', True)]], 'captura-3-checklist.png')
    captura('a11-fotos.png', [[('Fotos de', False)], [('evidencia', True)]], 'captura-4-fotos.png')
    captura('a18-firmas-listas.png', [[('Firmas del técnico', False)], [('y del cliente', True)]], 'captura-5-firmas.png')
    print('Listo:', SALIDA)
