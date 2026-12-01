# Arma el kit de redes sociales de SON (Instagram, Facebook y LinkedIn):
#   - foto de perfil 1080x1080 (sirve para las tres redes)
#   - portada de Facebook 1640x624 y banner de LinkedIn 1584x396
#   - 6 posts de lanzamiento 1080x1350 (4:5, sirven en las tres redes)
#   - 1 historia 1080x1920 para Instagram / Facebook
# Uso (desde la raíz del repo):  python src/tools/redes_graficos.py
import os
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
from play_store_graficos import (  # noqa: E402
    ancho_mixto, esquinas, fuente, sombra, texto_mixto,
    CANVAS, TINTA, CORAL, BLANCO, GRIS, CAPTURAS, RAIZ,
)

SALIDA = RAIZ / 'assets' / 'redes'
ORO = (217, 156, 19)          # #D99C13
TEXTO_OSC_2 = (179, 179, 179)  # #B3B3B3
LINEA = (213, 213, 213)       # #D5D5D5
LOGOS = RAIZ / 'design' / 'Logos'


def recortar(imagen):
    return imagen.crop(imagen.getbbox())


def isotipo(alto):
    im = recortar(Image.open(LOGOS / '5SINCOLOR.png').convert('RGBA'))
    return im.resize((round(im.width * alto / im.height), alto), Image.LANCZOS)


def logotipo(alto):
    """Reloj de arena coral + SON en dorado."""
    im = recortar(Image.open(LOGOS / '1SINCOLOR.png').convert('RGBA'))
    return im.resize((round(im.width * alto / im.height), alto), Image.LANCZOS)


def capa(lienzo, dibujar):
    """Dibuja con transparencia real (ImageDraw sobre RGBA pisa el alfa en vez de mezclar)."""
    c = Image.new('RGBA', lienzo.size, (0, 0, 0, 0))
    dibujar(ImageDraw.Draw(c))
    lienzo.alpha_composite(c)


def eyebrow(lienzo, x, y, texto, tamano=26, fondo=CORAL + (31,), color=CORAL):
    """Píldora en mayúsculas con tracking amplio. Devuelve el ancho."""
    letra = fuente('Inter-SemiBold.ttf', tamano)
    tracking = 2.6
    ancho = sum(letra.getlength(c) + tracking for c in texto) - tracking
    alto = tamano + 28
    capa(lienzo, lambda d: d.rounded_rectangle((x, y, x + ancho + 52, y + alto), alto / 2, fill=fondo))
    d = ImageDraw.Draw(lienzo)
    cx = x + 26
    for c in texto:
        d.text((cx, y + 12), c, font=letra, fill=color)
        cx += letra.getlength(c) + tracking
    return ancho + 52


def titular(lienzo, x, y, lineas, tamano, color, interlineado=1.12, centrado_en=None):
    d = ImageDraw.Draw(lienzo)
    for partes in lineas:
        lx = x if centrado_en is None else centrado_en - ancho_mixto(partes, tamano, -1.5) / 2
        texto_mixto(d, lx, y, partes, tamano, color, tracking=-1.5)
        y += round(tamano * interlineado)
    return y


def texto(lienzo, x, y, cadena, tamano, color, peso='Regular'):
    ImageDraw.Draw(lienzo).text((x, y), cadena, font=fuente(f'Inter-{peso}.ttf', tamano), fill=color)


def pildora(lienzo, x, y, cadena, tamano, fondo, color, alto=None, icono=None):
    """Píldora con texto (y opcionalmente un círculo con flecha a la derecha). Devuelve el ancho."""
    letra = fuente('Inter-SemiBold.ttf', tamano)
    alto = alto or tamano + 36
    ancho = letra.getlength(cadena) + 64 + (alto - 8 if icono else 0)
    d = ImageDraw.Draw(lienzo)
    d.rounded_rectangle((x, y, x + ancho, y + alto), alto / 2, fill=fondo)
    d.text((x + 32, y + (alto - tamano) / 2 - tamano * 0.12), cadena, font=letra, fill=color)
    if icono:
        r = (alto - 12) / 2
        cx, cy = x + ancho - 6 - r, y + alto / 2
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=icono[0])
        flecha(d, cx, cy, r * 0.42, icono[1], ancho_linea=max(3, round(r / 7)))
    return ancho


def flecha(d, cx, cy, t, color, ancho_linea=4):
    """Flecha diagonal ↗ como la del botón de la landing."""
    d.line((cx - t, cy + t, cx + t, cy - t), fill=color, width=ancho_linea)
    d.line((cx - t * 0.2, cy - t, cx + t, cy - t), fill=color, width=ancho_linea)
    d.line((cx + t, cy - t, cx + t, cy + t * 0.2), fill=color, width=ancho_linea)


def tilde(d, cx, cy, t, color, ancho_linea=5):
    d.line((cx - t, cy, cx - t * 0.3, cy + t * 0.7, cx + t, cy - t * 0.7), fill=color, width=ancho_linea, joint='curve')


def cruz(d, cx, cy, t, color, ancho_linea=5):
    d.line((cx - t, cy - t, cx + t, cy + t), fill=color, width=ancho_linea)
    d.line((cx - t, cy + t, cx + t, cy - t), fill=color, width=ancho_linea)


def telefono(lienzo, archivo, x, y, ancho, alto_max, borde=12, radio=56, opacidad_sombra=40):
    """Captura de la app en un marco de teléfono; si no entra, queda cortada abajo (asoma por el borde)."""
    pantalla = Image.open(CAPTURAS / archivo).convert('RGB')
    pantalla = pantalla.resize((ancho, round(pantalla.height * ancho / pantalla.width)), Image.LANCZOS)
    pantalla = pantalla.crop((0, 0, ancho, min(pantalla.height, alto_max - 2 * borde)))
    marco = Image.new('RGB', (ancho + 2 * borde, pantalla.height + 2 * borde), TINTA)
    marco.paste(pantalla, (borde, borde))
    marco = esquinas(marco, radio)
    sombra(lienzo, (x, y, x + marco.width, y + marco.height), radio, opacidad=opacidad_sombra)
    lienzo.alpha_composite(marco, (x, y))


def ventana(lienzo, archivo, x, y, ancho, recorte=None, radio=20, opacidad_sombra=40):
    """Captura del panel web en una tarjeta de navegador."""
    pantalla = Image.open(CAPTURAS / archivo).convert('RGB')
    if recorte:
        pantalla = pantalla.crop(recorte)
    pantalla = pantalla.resize((ancho, round(pantalla.height * ancho / pantalla.width)), Image.LANCZOS)
    barra = max(22, round(ancho * 0.035))
    tarjeta = Image.new('RGB', (ancho, pantalla.height + barra), BLANCO)
    d = ImageDraw.Draw(tarjeta)
    for i in range(3):
        r = barra * 0.16
        cx = barra * 0.7 + i * barra * 0.55
        d.ellipse((cx - r, barra / 2 - r, cx + r, barra / 2 + r), fill=LINEA)
    tarjeta.paste(pantalla, (0, barra))
    tarjeta = esquinas(tarjeta, radio)
    sombra(lienzo, (x, y, x + tarjeta.width, y + tarjeta.height), radio, opacidad=opacidad_sombra)
    lienzo.alpha_composite(tarjeta, (x, y))
    return tarjeta.height


def circulo(lienzo, caja, color):
    capa(lienzo, lambda d: d.ellipse(caja, fill=color))


def guardar(lienzo, nombre):
    destino = SALIDA / nombre
    destino.parent.mkdir(parents=True, exist_ok=True)
    # Se guarda aparte y después se reemplaza: en esta PC sobrescribir el PNG directamente falla.
    temporal = destino.with_name('_' + destino.name)
    lienzo.convert('RGB').save(temporal, format='PNG', optimize=True)
    os.replace(temporal, destino)


def nuevo(ancho, alto, fondo):
    return Image.new('RGBA', (ancho, alto), fondo + (255,))


# ---------------------------------------------------------------- perfil y portadas

def perfil():
    # Las redes recortan la foto en círculo: el reloj queda dentro del 55% central.
    lienzo = nuevo(1080, 1080, TINTA)
    iso = isotipo(500)
    lienzo.alpha_composite(iso, ((1080 - iso.width) // 2, (1080 - iso.height) // 2))
    guardar(lienzo, 'perfil/SON-perfil-1080.png')


def portada_facebook():
    # 1640x624. En el celular Facebook muestra solo el centro (~1110 px de ancho): todo va entre x=265 y x=1375.
    lienzo = nuevo(1640, 624, TINTA)
    circulo(lienzo, (980, 90, 1640, 750), CORAL + (255,))
    logo = logotipo(46)
    lienzo.alpha_composite(logo, (300, 150))
    y = titular(lienzo, 300, 240, [[('Toda su operación', False)], [('técnica, ', False), ('sincronizada', True)], [('y bajo control', True)]], 54, BLANCO)
    texto(lienzo, 302, y + 18, 'Órdenes · App de campo · Informes PDF', 22, TEXTO_OSC_2, 'Medium')
    ventana(lienzo, 'p03-inicio.png', 850, 160, 520, opacidad_sombra=90)
    guardar(lienzo, 'portadas/facebook-portada-1640x624.png')


def banner_linkedin():
    # 1584x396. El logo de la página tapa la esquina inferior izquierda: el contenido va del centro a la derecha.
    lienzo = nuevo(1584, 396, CANVAS)
    circulo(lienzo, (1150, 40, 1700, 590), CORAL + (255,))
    eyebrow(lienzo, 520, 78, 'GESTIÓN OPERATIVA EN TERRENO', tamano=17)
    titular(lienzo, 520, 140, [[('Del campo al informe,', False)], [('sin pasos manuales', True)]], 50, TINTA)
    texto(lienzo, 522, 278, 'sonoperation.com', 22, GRIS, 'Medium')
    ventana(lienzo, 'p15-analisis-2.png', 1060, 70, 440, opacidad_sombra=50)
    telefono(lienzo, 'a03-jornada.png', 1390, 130, 150, 300, borde=7, radio=26, opacidad_sombra=60)
    guardar(lienzo, 'portadas/linkedin-banner-1584x396.png')


# ---------------------------------------------------------------- posts 1080x1350

M = 88  # margen de los posts


def post_1_presentacion():
    lienzo = nuevo(1080, 1350, TINTA)
    circulo(lienzo, (420, 760, 1380, 1720), CORAL + (255,))
    lienzo.alpha_composite(logotipo(54), (M, M))
    eyebrow(lienzo, M, 222, 'GESTIÓN OPERATIVA EN TERRENO', fondo=CORAL + (40,))
    y = titular(lienzo, M, 312, [[('Toda su operación', False)], [('técnica, ', False), ('sincronizada', True)], [('y bajo control', True)]], 76, BLANCO)
    texto(lienzo, M + 2, y + 24, 'Órdenes · App de campo · Informes PDF', 30, TEXTO_OSC_2, 'Medium')
    ventana(lienzo, 'p03-inicio.png', M, 830, 640, opacidad_sombra=100)
    telefono(lienzo, 'a03-jornada.png', 690, 760, 300, 700, borde=10, radio=44, opacidad_sombra=110)
    guardar(lienzo, 'posts/01-presentacion.png')


def post_2_problema():
    lienzo = nuevo(1080, 1350, CANVAS)
    eyebrow(lienzo, M, M, '¿TE SUENA?')
    titular(lienzo, M, 178, [[('Visitas en papel,', False)], [('informes ', False), ('atrasados', True)]], 76, TINTA)
    filas = ['Planillas en papel', 'Excel que nadie actualiza', 'Fotos perdidas en WhatsApp', 'Pasar todo en limpio a la noche']
    y = 420
    for fila in filas:
        sombra(lienzo, (M, y, 1080 - M, y + 104), 52, opacidad=12, desenfoque=20, desplazamiento=6)
        d = ImageDraw.Draw(lienzo)
        d.rounded_rectangle((M, y, 1080 - M, y + 104), 52, fill=BLANCO)
        d.ellipse((M + 22, y + 22, M + 82, y + 82), fill=CANVAS)
        cruz(d, M + 52, y + 52, 11, GRIS, 5)
        texto(lienzo, M + 112, y + 32, fila, 32, GRIS, 'Medium')
        y += 128
    # Bloque oscuro con la solución
    y += 24
    d = ImageDraw.Draw(lienzo)
    d.rounded_rectangle((M, y, 1080 - M, 1350 - M), 32, fill=TINTA)
    iso = isotipo(70)
    lienzo.alpha_composite(iso, (M + 48, y + (1350 - M - y - 70) // 2))
    titular(lienzo, M + 148, y + (1350 - M - y) // 2 - 50, [[('Todo en ', False), ('SON', True)], [('un solo lugar', True)]], 44, BLANCO, interlineado=1.15)
    guardar(lienzo, 'posts/02-problema.png')


def post_3_flujo():
    lienzo = nuevo(1080, 1350, CANVAS)
    eyebrow(lienzo, M, M, 'CÓMO FUNCIONA')
    titular(lienzo, M, 178, [[('Del campo al informe,', False)], [('sin pasos manuales', True)]], 72, TINTA)
    pasos = [
        ('Planificación', 'Órdenes, recurrencias y checklist'),
        ('Ejecución con GPS', 'Check-in, fotos, controles y firmas'),
        ('Informe automático', 'El PDF se arma solo y va al cliente'),
        ('Seguimiento', 'Indicadores, vencimientos y encuestas'),
    ]
    y0, paso_alto, gap = 410, 182, 24
    cx = M + 56
    # Línea de conexión entre pasos
    d = ImageDraw.Draw(lienzo)
    for yy in range(y0 + 91, y0 + 3 * (paso_alto + gap) + 91, 18):
        d.line((cx, yy, cx, yy + 8), fill=CORAL, width=4)
    for i, (titulo, detalle) in enumerate(pasos):
        y = y0 + i * (paso_alto + gap)
        sombra(lienzo, (M, y, 1080 - M, y + paso_alto), 28, opacidad=12, desenfoque=20, desplazamiento=6)
        d = ImageDraw.Draw(lienzo)
        d.rounded_rectangle((M + 120, y, 1080 - M, y + paso_alto), 28, fill=BLANCO)
        oscuro = i < 3
        d.ellipse((cx - 44, y + paso_alto / 2 - 44, cx + 44, y + paso_alto / 2 + 44), fill=TINTA if oscuro else CORAL)
        num = f'0{i + 1}'
        letra = fuente('PlusJakartaSans-Bold.ttf', 34)
        d.text((cx - letra.getlength(num) / 2, y + paso_alto / 2 - 23), num, font=letra, fill=BLANCO if oscuro else TINTA)
        texto_mixto(d, M + 160, y + 44, [(titulo, True)], 40, TINTA, tracking=-1)
        texto(lienzo, M + 160, y + 106, detalle, 28, GRIS)
    guardar(lienzo, 'posts/03-como-funciona.png')


def post_4_app():
    lienzo = nuevo(1080, 1350, CANVAS)
    circulo(lienzo, (160, 640, 1160, 1640), CORAL + (255,))
    eyebrow(lienzo, M, M, 'APP DE CAMPO')
    titular(lienzo, M, 178, [[('Check-in, fotos y firmas,', False)], [('desde el celular', True)]], 68, TINTA)
    texto(lienzo, M + 2, 350, 'Con o sin señal: se envía sola al volver la conexión.', 28, GRIS)
    telefono(lienzo, 'a11-fotos.png', 150, 470, 380, 900, opacidad_sombra=60)
    telefono(lienzo, 'a18-firmas-listas.png', 560, 540, 380, 900, opacidad_sombra=80)
    guardar(lienzo, 'posts/04-app-de-campo.png')


def post_5_informe():
    lienzo = nuevo(1080, 1350, TINTA)
    circulo(lienzo, (-260, 700, 700, 1660), CORAL + (255,))
    eyebrow(lienzo, M, M, 'INFORME AUTOMÁTICO', fondo=CORAL + (40,))
    titular(lienzo, M, 178, [[('El informe en PDF', False)], [('se arma solo', True)]], 76, BLANCO)
    # Informe recortado sin el membrete de la consultora (logo arriba y datos de contacto abajo).
    hoja = Image.open(CAPTURAS / 'i01-informe.png').convert('RGB').crop((80, 200, 1326, 1500))
    ancho = 540
    hoja = hoja.resize((ancho, round(hoja.height * ancho / hoja.width)), Image.LANCZOS)
    tarjeta = Image.new('RGB', (ancho + 64, hoja.height + 64), BLANCO)
    tarjeta.paste(hoja, (32, 32))
    tarjeta = esquinas(tarjeta, 28)
    x, y = 1080 - M - tarjeta.width, 500
    alto_visible = 1350 - y + 40
    tarjeta = tarjeta.crop((0, 0, tarjeta.width, min(tarjeta.height, alto_visible)))
    sombra(lienzo, (x, y, x + tarjeta.width, y + tarjeta.height), 28, opacidad=110)
    lienzo.alpha_composite(tarjeta, (x, y))
    yy = 560
    for etiqueta in ('Con su membrete', 'Fotos y firmas', 'Enviado al cliente'):
        pildora(lienzo, M, yy, etiqueta, 24, BLANCO, TINTA, alto=64)
        yy += 88
    guardar(lienzo, 'posts/05-informe-automatico.png')


def oferta(alto, nombre):
    """Plan fundador (de ESTRATEGIA DE ADQUISICION.pdf). Sirve para post (1350) y para historia (1920)."""
    lienzo = nuevo(1080, alto, CORAL)
    extra = (alto - 1350) // 2
    top = M + (extra // 2 if alto > 1350 else 0) + (100 if alto > 1350 else 0)
    d = ImageDraw.Draw(lienzo)
    # Isotipo en círculo de tinta (como en la barra de la landing)
    d.ellipse((M, top, M + 96, top + 96), fill=TINTA)
    iso = isotipo(50)
    lienzo.alpha_composite(iso, (M + 48 - iso.width // 2, top + 23))
    eyebrow(lienzo, M + 120, top + 22, 'PLAN FUNDADOR', fondo=TINTA + (255,), color=BLANCO)
    y = top + 170 + extra // 3
    letra = fuente('PlusJakartaSans-Bold.ttf', 230)
    texto_mixto(d, M - 10, y, [('30 días', True)], 230, TINTA, tracking=-6)
    y += 270
    y = titular(lienzo, M, y, [[('gratis para ', False), ('todo su equipo', True)]], 56, TINTA)
    y += 70 + extra // 3
    for item in ('Hasta 10 técnicos', 'Carga inicial sin cargo', 'Actas con su membrete', 'Sin tarjeta ni contrato'):
        d.ellipse((M, y, M + 64, y + 64), fill=TINTA)
        tilde(d, M + 32, y + 32, 14, CORAL, 6)
        texto(lienzo, M + 92, y + 12, item, 34, TINTA, 'SemiBold')
        y += 92
    by = alto - M - 112 - (extra // 2 if alto > 1350 else 0)
    pildora(lienzo, M, by, 'Pida su demo', 34, TINTA, BLANCO, alto=112, icono=(CORAL, TINTA))
    texto(lienzo, 1080 - M - fuente('Inter-SemiBold.ttf', 28).getlength('sonoperation.com'), by + 38, 'sonoperation.com', 28, TINTA, 'SemiBold')
    guardar(lienzo, nombre)


RELLENO = (231, 231, 231)  # #E7E7E7


def cohete(lado=2000):
    """Cohete plano en coral, apuntando arriba a la derecha como el emoji. Se dibuja grande y se achica para que quede liso."""
    im = Image.new('RGBA', (lado, lado), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = lado / 2
    s = lado / 2000
    # Llama (dorado, con el centro coral)
    llama = [(c - 80 * s, 1400 * s), (c + 80 * s, 1400 * s), (c + 60 * s, 1530 * s), (c, 1720 * s), (c - 60 * s, 1530 * s)]
    d.polygon(llama, fill=ORO)
    d.polygon([(c - 40 * s, 1400 * s), (c + 40 * s, 1400 * s), (c + 28 * s, 1500 * s), (c, 1600 * s), (c - 28 * s, 1500 * s)], fill=CORAL)
    # Aletas
    d.polygon([(c - 170 * s, 1040 * s), (c - 330 * s, 1280 * s), (c - 330 * s, 1420 * s), (c - 170 * s, 1320 * s)], fill=CORAL)
    d.polygon([(c + 170 * s, 1040 * s), (c + 330 * s, 1280 * s), (c + 330 * s, 1420 * s), (c + 170 * s, 1320 * s)], fill=CORAL)
    # Tobera
    d.polygon([(c - 110 * s, 1340 * s), (c + 110 * s, 1340 * s), (c + 85 * s, 1410 * s), (c - 85 * s, 1410 * s)], fill=LINEA)
    # Cuerpo: punta ojival + tramo recto
    puntos = []
    for i in range(41):
        t = i / 40
        puntos.append((c - 180 * s * (1 - (1 - t) ** 2), (280 + 520 * t) * s))
    izquierda = puntos + [(c - 180 * s, 1360 * s)]
    derecha = [(2 * c - x, y) for x, y in reversed(izquierda)]
    d.polygon(izquierda + derecha, fill=CORAL)
    # Ventana
    d.ellipse((c - 95 * s, 720 * s, c + 95 * s, 910 * s), fill=TINTA)
    d.ellipse((c - 62 * s, 753 * s, c + 62 * s, 877 * s), fill=CANVAS)
    return im.rotate(-45, resample=Image.BICUBIC, center=(c, c))


def celular(lado=2000):
    """Celular coral con la jornada en pantalla: dos tarjetas y una tilde."""
    im = Image.new('RGBA', (lado, lado), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    s = lado / 2000
    d.rounded_rectangle((640 * s, 300 * s, 1360 * s, 1700 * s), 130 * s, fill=CORAL)
    d.rounded_rectangle((700 * s, 380 * s, 1300 * s, 1560 * s), 70 * s, fill=CANVAS)
    d.rounded_rectangle((900 * s, 420 * s, 1100 * s, 460 * s), 20 * s, fill=TINTA)       # parlante
    d.rounded_rectangle((900 * s, 1600 * s, 1100 * s, 1640 * s), 20 * s, fill=TINTA)     # barra de inicio
    for i, y in enumerate((560, 860)):
        d.rounded_rectangle((770 * s, y * s, 1230 * s, (y + 230) * s), 40 * s, fill=TINTA if i == 0 else LINEA)
        d.ellipse((810 * s, (y + 55) * s, 930 * s, (y + 175) * s), fill=CORAL if i == 0 else CANVAS)
        d.rounded_rectangle((960 * s, (y + 70) * s, 1180 * s, (y + 110) * s), 20 * s, fill=CANVAS if i == 0 else TINTA)
        d.rounded_rectangle((960 * s, (y + 135) * s, 1110 * s, (y + 165) * s), 15 * s, fill=TEXTO_OSC_2 if i == 0 else GRIS)
    tilde(d, 870 * s, 675 * s, 32 * s, TINTA, round(16 * s))
    # Botón coral abajo
    d.rounded_rectangle((770 * s, 1380 * s, 1230 * s, 1480 * s), 50 * s, fill=CORAL)
    return im


def informe(lado=2000):
    """Hoja coral con la esquina doblada, renglones y una insignia dorada con tilde."""
    im = Image.new('RGBA', (lado, lado), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    s = lado / 2000
    x0, y0, x1, y1, doblez = 560, 260, 1360, 1560, 260
    d.polygon([(x0 * s, y0 * s), ((x1 - doblez) * s, y0 * s), (x1 * s, (y0 + doblez) * s), (x1 * s, y1 * s), (x0 * s, y1 * s)], fill=CORAL)
    d.polygon([((x1 - doblez) * s, y0 * s), ((x1 - doblez) * s, (y0 + doblez) * s), (x1 * s, (y0 + doblez) * s)], fill=CANVAS)
    for y, ancho in ((620, 520), (740, 600), (860, 600), (980, 440), (1100, 560)):
        d.rounded_rectangle((660 * s, y * s, (660 + ancho) * s, (y + 50) * s), 25 * s, fill=TINTA)
    # Insignia
    cx, cy, r = 1340, 1500, 260
    d.ellipse(((cx - r - 40) * s, (cy - r - 40) * s, (cx + r + 40) * s, (cy + r + 40) * s), fill=TINTA)
    d.ellipse(((cx - r) * s, (cy - r) * s, (cx + r) * s, (cy + r) * s), fill=ORO)
    tilde(d, cx * s, cy * s, 110 * s, TINTA, round(46 * s))
    return im


def pregunta(lado=2000):
    """Globo de diálogo coral con un signo de pregunta."""
    im = Image.new('RGBA', (lado, lado), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    s = lado / 2000
    d.rounded_rectangle((320 * s, 360 * s, 1680 * s, 1440 * s), 300 * s, fill=CORAL)
    d.polygon([(560 * s, 1380 * s), (900 * s, 1380 * s), (460 * s, 1700 * s)], fill=CORAL)
    letra = fuente('PlusJakartaSans-Bold.ttf', round(820 * s))
    caja = d.textbbox((0, 0), '?', font=letra)
    d.text((1000 * s - (caja[0] + caja[2]) / 2, 900 * s - (caja[1] + caja[3]) / 2), '?', font=letra, fill=TINTA)
    return im


def destacada(dibujo, nombre, tamano=600):
    # Instagram recorta la portada de la destacada en un círculo al centro: el dibujo queda dentro de ~600 px.
    lienzo = nuevo(1080, 1920, TINTA)
    dibujo = recortar(dibujo)
    dibujo.thumbnail((tamano, tamano), Image.LANCZOS)
    lienzo.alpha_composite(dibujo, ((1080 - dibujo.width) // 2, (1920 - dibujo.height) // 2))
    guardar(lienzo, f'destacadas/{nombre}')


def destacadas():
    destacada(cohete(), 'destacada-cohete.png')        # Demo
    destacada(celular(), 'destacada-app.png', 640)
    destacada(informe(), 'destacada-informes.png', 610)
    destacada(pregunta(), 'destacada-preguntas.png', 540)


if __name__ == '__main__':
    destacadas()
    perfil()
    portada_facebook()
    banner_linkedin()
    post_1_presentacion()
    post_2_problema()
    post_3_flujo()
    post_4_app()
    post_5_informe()
    oferta(1350, 'posts/06-plan-fundador.png')
    oferta(1920, 'historias/historia-plan-fundador.png')
    print('Listo:', SALIDA)
