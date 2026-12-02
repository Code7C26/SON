# Arma el merch impreso de SON para la presentación del proyecto (PDF a tamaño real, con marcas de corte):
#   - identificadores de solapa 9 x 5,5 cm (tipo pin)
#   - credencial colgante 10 x 14 cm, doble faz (se dobla)
#   - chapas / botones de 58 mm
#   - plancha de stickers A4
#   - tarjetas personales 9 x 5 cm (frente y dorso)
#   - cartel de mesa (A4 que se dobla en carpa)
#   - volantes 13,6 x 19,6 cm (2 por A4)
#   - cartel "Probalo en vivo" A3 (y versión A4)
#   - pantalla de espera 1920 x 1080 para el proyector
# Usa el logo y el QR del afiche (assets/merch/_fuente) y las fuentes del proyecto.
# Uso (desde la raíz del repo):  python src/tools/merch_graficos.py
import base64
import os
import re
import shutil
import subprocess
import tempfile
from io import BytesIO
from pathlib import Path

from PIL import Image

RAIZ = Path(__file__).resolve().parents[2]
FUENTES = RAIZ / 'src' / 'son_tecnico' / 'assets' / 'fonts'
SALIDA = RAIZ / 'assets' / 'merch'
FUENTE = SALIDA / '_fuente'
NAVEGADORES = [
    Path(r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'),
    Path(r'C:\Program Files\Microsoft\Edge\Application\msedge.exe'),
    Path(r'C:\Program Files\Google\Chrome\Application\chrome.exe'),
]

# ---------------------------------------------------------------- datos (editar acá)
NOMBRE = 'Francina'
APELLIDO = 'De Napoli'
ROL = 'Fundadora'
CORREO = 'sonoperationn@gmail.com'
WEB = 'sonoperation.com'
CIUDAD = 'Córdoba, Argentina'
EVENTO = 'Presentación de proyecto'
ANIO = '2026'

# ---------------------------------------------------------------- recursos


def data_uri(imagen):
    buf = BytesIO()
    imagen.save(buf, format='PNG', optimize=True)
    return 'data:image/png;base64,' + base64.b64encode(buf.getvalue()).decode()


def logos():
    claro_sobre_oscuro = Image.open(FUENTE / 'logo-0.png').convert('RGBA')   # reloj coral + SON blanco
    tinta = Image.open(FUENTE / 'logo-1.png').convert('RGBA')               # todo en tinta
    # Para fondos claros: reloj coral + SON en tinta (se recolorea el blanco del logo del afiche).
    pix = claro_sobre_oscuro.load()
    sobre_claro = claro_sobre_oscuro.copy()
    dst = sobre_claro.load()
    for y in range(claro_sobre_oscuro.height):
        for x in range(claro_sobre_oscuro.width):
            r, g, b, a = pix[x, y]
            if a and r > 200 and g > 200 and b > 200:
                dst[x, y] = (46, 46, 46, a)
    return {'osc': data_uri(claro_sobre_oscuro), 'cla': data_uri(sobre_claro), 'tinta': data_uri(tinta)}


LOGO = logos()
QR_SVG = (FUENTE / 'qr.svg').read_text(encoding='utf-8')


def logo(variante, alto, extra=''):
    return f'<img class="logo" src="{LOGO[variante]}" style="height:{alto}mm;{extra}" alt="SON">'


def qr(tamano, tinta='#2E2E2E', fondo='#FFFFFF', extra=''):
    svg = re.sub(r'<svg class="qr"', f'<svg class="qr" style="width:{tamano}mm;height:{tamano}mm;{extra}"', QR_SVG)
    return svg.replace('fill="#FFFFFF"', f'fill="{fondo}"').replace('fill="#2E2E2E"', f'fill="{tinta}"')


def reloj(tamano, color='var(--coral)', extra=''):
    return (f'<svg class="reloj" viewBox="0 0 300 300" style="width:{tamano}mm;height:{tamano}mm;{extra}" aria-hidden="true">'
            f'<path d="M0 0H300A150 150 0 0 1 0 0ZM0 300H300A150 150 0 0 0 0 300Z" fill="{color}"/></svg>')


def reloj_linea(tamano, trazo_mm, color='var(--coral)', extra='', relleno='var(--coral)'):
    """Reloj de arena en línea, con la arena caída (mitad de abajo llena)."""
    t = trazo_mm * 300 / tamano
    return (f'<svg class="reloj" viewBox="{-t} {-t} {300 + 2 * t} {300 + 2 * t}" style="width:{tamano}mm;height:{tamano}mm;{extra}" aria-hidden="true">'
            f'<path d="M0 300H300A150 150 0 0 0 0 300Z" fill="{relleno}"/>'
            f'<path d="M0 0H300A150 150 0 0 1 0 0ZM0 300H300A150 150 0 0 0 0 300Z" fill="none" stroke="{color}" stroke-width="{t}"/></svg>')


TILDE = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12.5l4.5 4.5L19 7.5" fill="none" stroke="currentColor" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"/></svg>'
PIN = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 22s7-6.2 7-12a7 7 0 1 0-14 0c0 5.8 7 12 7 12z" fill="currentColor"/><circle cx="12" cy="10" r="2.6" fill="var(--coral)"/></svg>'
FLECHA = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 12h17M14 6l6 6-6 6" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg>'

# ---------------------------------------------------------------- estilos

CSS = """
@font-face { font-family: 'Plus Jakarta Sans'; src: url('@F/PlusJakartaSans-Regular.ttf'); font-weight: 400; }
@font-face { font-family: 'Plus Jakarta Sans'; src: url('@F/PlusJakartaSans-Medium.ttf'); font-weight: 500; }
@font-face { font-family: 'Plus Jakarta Sans'; src: url('@F/PlusJakartaSans-SemiBold.ttf'); font-weight: 600; }
@font-face { font-family: 'Plus Jakarta Sans'; src: url('@F/PlusJakartaSans-Bold.ttf'); font-weight: 700; }
@font-face { font-family: 'Inter'; src: url('@F/Inter-Regular.ttf'); font-weight: 400; }
@font-face { font-family: 'Inter'; src: url('@F/Inter-Medium.ttf'); font-weight: 500; }
@font-face { font-family: 'Inter'; src: url('@F/Inter-SemiBold.ttf'); font-weight: 600; }
@font-face { font-family: 'Inter'; src: url('@F/Inter-Bold.ttf'); font-weight: 700; }

:root {
  --canvas: #F4F4F4; --blanco: #FFFFFF; --tinta: #2E2E2E; --coral: #FF6147; --dorado: #D99C13;
  --t2: #6E6E6E; --muted: #9A9A9A; --borde: #D5D5D5; --relleno: #E7E7E7;
  --o-t2: #B3B3B3; --o-borde: #4C4C4C; --o-tarjeta: #353535;
  --coral-12: rgba(255, 97, 71, .12); --coral-18: rgba(255, 97, 71, .18); --dorado-14: rgba(217, 156, 19, .14);
  --display: 'Plus Jakarta Sans', sans-serif; --ui: 'Inter', sans-serif;
}
* { box-sizing: border-box; margin: 0; padding: 0; }
html { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
body { font-family: var(--ui); color: var(--tinta); background: #fff; -webkit-font-smoothing: antialiased; }
b { font-weight: 700; }
svg { display: block; }

.hoja { position: relative; overflow: hidden; background: #fff; break-after: page; }
.hoja:last-child { break-after: auto; }
.pieza { position: absolute; overflow: hidden; }
.pieza.libre { overflow: visible; }
.pieza.circulo { border-radius: 50%; }
.area { position: relative; width: 100%; height: 100%; }
.panel { position: absolute; overflow: hidden; }
.marcas { position: absolute; left: 0; top: 0; pointer-events: none; }
.pie { position: absolute; left: 0; right: 0; text-align: center; font: 500 2.3mm/1 var(--ui); color: var(--muted); letter-spacing: .02em; }

.osc { background: var(--tinta); color: var(--blanco); }
.cla { background: var(--canvas); color: var(--tinta); }
.cor { background: var(--coral); color: var(--tinta); }
.oro { background: var(--dorado); color: var(--tinta); }
.bla { background: var(--blanco); color: var(--tinta); }

.logo { display: block; width: auto; }
.d { font-family: var(--display); font-weight: 400; letter-spacing: -.02em; }
.d b { font-weight: 700; }
.centro { position: absolute; inset: 0; display: flex; flex-direction: column; align-items: center; justify-content: center; text-align: center; }
.ceja { display: inline-flex; align-items: center; height: 2.3em; padding: 0 1.05em; border-radius: 999px; font-family: var(--ui); font-weight: 600; letter-spacing: .13em; text-transform: uppercase; white-space: nowrap; background: var(--coral-12); color: var(--coral); }
.ceja.solida { background: var(--coral); color: var(--tinta); }
.ceja.tinta { background: var(--tinta); color: var(--blanco); }
.ceja.borde { background: none; border: .3mm solid var(--o-borde); color: var(--o-t2); }
.ceja.punto::before { content: ""; width: .55em; height: .55em; border-radius: 50%; background: var(--coral); margin-right: .7em; }
.coral { color: var(--coral); }

/* Identificador de solapa 90 x 55 */
.ident .logo { position: absolute; left: 6mm; top: 6mm; }
.ident .nom { position: absolute; left: 6mm; bottom: 13.5mm; font-size: 8mm; line-height: 1.02; }
.ident .nom b { display: block; }
.ident .ceja { position: absolute; left: 6mm; bottom: 6mm; font-size: 2.25mm; }
.ident .reloj { position: absolute; right: 7mm; top: 50%; transform: translateY(-50%); }
.ident .escribir { position: absolute; left: 6mm; bottom: 6mm; width: 58mm; height: 15mm; border-radius: 3mm; background: var(--blanco); border: .25mm solid var(--borde); }
.ident .ceja.arriba { bottom: auto; top: 14.5mm; }

/* Credencial colgante 100 x 140 */
.cred .top { position: absolute; left: 9mm; right: 9mm; top: 9mm; display: flex; justify-content: space-between; align-items: center; padding-bottom: 7mm; border-bottom: .3mm solid var(--o-borde); }
.cred .top .ceja { font-size: 2.5mm; }
.cred .cuerpo { position: absolute; left: 9mm; right: 9mm; top: 35mm; }
.cred .cuerpo .ceja { font-size: 2.5mm; background: var(--coral-18); }
.cred .nom { margin-top: 6mm; font-size: 12.5mm; line-height: 1.02; }
.cred .nom b { display: block; }
.cred .rol { margin-top: 4mm; font: 500 4.2mm/1.2 var(--ui); color: var(--o-t2); }
.cred .circ { position: absolute; left: 52mm; top: 92mm; width: 78mm; height: 78mm; border-radius: 50%; background: var(--coral); }
.cred .circ .reloj { position: absolute; left: 11mm; top: 11mm; }
.cred .web { position: absolute; left: 9mm; bottom: 9mm; font: 500 3.4mm/1 var(--ui); color: var(--o-t2); }
.dorso h2 { font-size: 11mm; line-height: 1.04; }
.dorso h2 b { display: block; }
.dorso .qr { margin-top: 8mm; border-radius: 4mm; outline: .3mm solid var(--borde); }
.dorso .web { margin-top: 6mm; font: 600 4.6mm/1 var(--ui); }
.dorso .logo { position: absolute; bottom: 8mm; left: 50%; transform: translateX(-50%); }

/* Chapas 58 mm */
.chapa .uno { font-size: 7mm; line-height: 1.08; }
.chapa .uno b { display: block; }
.chapa .kpi { font: 700 15mm/.9 var(--display); letter-spacing: -.03em; }
.chapa .kpi-l { margin-top: 2.5mm; font: 600 3.6mm/1 var(--ui); letter-spacing: .14em; text-transform: uppercase; color: var(--coral); }
.chapa .ok { width: 11mm; height: 11mm; border-radius: 50%; background: var(--tinta); color: var(--dorado); padding: 2mm; margin-bottom: 3mm; }
.chapa .sin { font: 700 8mm/1 var(--display); letter-spacing: -.02em; }
.chapa .peq { margin-top: 2mm; font: 600 3mm/1 var(--ui); }
.chapa .sup { font: 600 3mm/1 var(--ui); letter-spacing: .14em; text-transform: uppercase; margin-bottom: 2mm; }

/* Stickers */
.stk-linea { font-size: 6mm; white-space: nowrap; }
.stk-checks { position: absolute; inset: 0; padding: 0 9mm; display: flex; flex-direction: column; justify-content: center; gap: 3.2mm; }
.stk-checks div { display: flex; align-items: center; gap: 3mm; font: 600 5mm/1 var(--ui); }
.stk-checks svg { width: 8mm; height: 8mm; border-radius: 50%; background: var(--tinta); color: var(--coral); padding: 1.6mm; flex: none; }
.stk-pin { position: absolute; inset: 0; padding: 0 8mm; display: flex; flex-direction: column; justify-content: center; }
.stk-pin .ico { width: 11mm; height: 11mm; border-radius: 50%; background: var(--coral); color: var(--tinta); padding: 2mm; margin-bottom: 4mm; }
.stk-pin .ico svg circle { fill: var(--coral); }
.stk-pin p { font-size: 7.4mm; line-height: 1.04; }
.stk-pin p b { display: block; }

/* Tarjetas personales 90 x 50 */
.tarj-f .logo { position: absolute; left: 50%; top: 50%; transform: translate(-50%, -50%); }
.tarj-f .circ { position: absolute; right: -16mm; bottom: -16mm; width: 34mm; height: 34mm; border-radius: 50%; background: var(--coral); }
.tarj-d .area { padding: 6mm; }
.tarj-d .nom { font-size: 5.2mm; line-height: 1.05; }
.tarj-d .rol { margin-top: 1.6mm; font: 500 2.8mm/1 var(--ui); color: var(--t2); }
.tarj-d .datos { position: absolute; left: 6mm; bottom: 6mm; font: 500 2.7mm/1.55 var(--ui); }
.tarj-d .datos span { color: var(--t2); }
.tarj-d .qr { position: absolute; right: 5mm; bottom: 5mm; border-radius: 1.6mm; }
.tarj-d .reloj { position: absolute; right: 6mm; top: 6mm; }

/* Cartel de mesa: paneles 194 x 136 */
.mesa-qr .area { display: flex; align-items: center; gap: 12mm; padding: 0 16mm; }
.mesa-qr .qr { border-radius: 4mm; flex: none; }
.mesa-qr h2 { font: 700 17mm/1 var(--display); letter-spacing: -.03em; }
.mesa-qr .web { margin-top: 5mm; font: 600 6mm/1 var(--ui); }
.mesa-qr .logo { margin-top: 10mm; }
.mesa-gancho .logo { position: absolute; left: 14mm; top: 13mm; }
.mesa-gancho h2 { position: absolute; left: 14mm; right: 60mm; top: 37mm; font-size: 9.6mm; line-height: 1.08; }
.mesa-gancho h2 b { color: var(--coral); }
.mesa-gancho .qrbox { position: absolute; right: 14mm; bottom: 13mm; text-align: center; }
.mesa-gancho .qr { border-radius: 3mm; }
.mesa-gancho .qrbox span { display: block; margin-top: 2.5mm; font: 600 3.2mm/1 var(--ui); color: var(--o-t2); }
.mesa-gancho .ceja { position: absolute; left: 14mm; bottom: 13mm; font-size: 2.8mm; }

/* Volante 136 x 196 */
.vol .cab { position: absolute; left: -2mm; right: -2mm; top: -2mm; height: 74mm; background: var(--tinta); color: var(--blanco); padding: 12mm 12mm 0; }
.vol .cab-top { display: flex; justify-content: space-between; align-items: center; padding-bottom: 6mm; border-bottom: .3mm solid var(--o-borde); }
.vol .cab-top .ceja { font-size: 2.1mm; }
.vol .cab h1 { margin-top: 8mm; font: 700 8.6mm/1.06 var(--display); letter-spacing: -.02em; }
.vol .cab h1 em { font-style: normal; color: var(--coral); }
.vol .cuerpo { position: absolute; left: 10mm; right: 10mm; top: 80mm; }
.vol .eti { display: flex; align-items: center; gap: 3mm; font: 600 2.4mm/1 var(--ui); letter-spacing: .14em; text-transform: uppercase; }
.vol .eti::before { content: ""; width: 7mm; height: .6mm; background: var(--coral); }
.vol .eti::after { content: ""; flex: 1; height: .25mm; background: var(--borde); }
.vol .pilares { margin-top: 4mm; display: grid; grid-template-columns: repeat(3, 1fr); gap: 2.5mm; }
.vol .pilar { background: var(--blanco); border: .25mm solid var(--borde); border-radius: 3.5mm; padding: 3mm; }
.vol .pilar .n { font: 700 7mm/.9 var(--display); color: var(--coral); letter-spacing: -.03em; }
.vol .pilar h3 { margin-top: 2.2mm; font: 700 3.3mm/1.15 var(--display); letter-spacing: -.01em; }
.vol .pilar .ceja { margin-top: 2.4mm; font-size: 1.9mm; background: var(--dorado-14); color: var(--tinta); letter-spacing: .06em; text-transform: none; }
.vol .pilar .ceja::before { content: ""; width: 1.1mm; height: 1.1mm; border-radius: 50%; background: var(--dorado); margin-right: 1mm; }
.vol .cambio { margin-top: 3mm; }
.vol .cambio div { display: grid; grid-template-columns: 1fr 5mm 1fr; gap: 2mm; align-items: center; padding: 2.2mm 0; border-bottom: .25mm solid var(--borde); font: 500 3.05mm/1.2 var(--ui); }
.vol .cambio div:last-child { border-bottom: 0; }
.vol .cambio span:first-child { color: var(--t2); }
.vol .cambio span:last-child { font-weight: 600; }
.vol .cambio svg { width: 5mm; height: 5mm; color: var(--coral); }
.vol .pie-cor { position: absolute; left: -2mm; right: -2mm; bottom: -2mm; height: 38mm; background: var(--coral); padding: 0 12mm 2mm; display: flex; align-items: center; gap: 7mm; }
.vol .pie-cor .qr { border-radius: 2.5mm; flex: none; }
.vol .pie-cor h2 { font: 700 8mm/1 var(--display); letter-spacing: -.03em; }
.vol .pie-cor p { margin-top: 2mm; font: 600 3.6mm/1 var(--ui); }

/* Volante de redes 136 x 196: título grande y un solo QR que lleva a sonoperation.com/redes */
.red .cab { position: absolute; left: -2mm; right: -2mm; top: -2mm; height: 100mm; background: var(--tinta); color: var(--blanco); padding: 12mm 12mm 0; }
.red .cab-top { display: flex; justify-content: space-between; align-items: center; padding-bottom: 6mm; border-bottom: .3mm solid var(--o-borde); }
.red .cab-top .ceja { font-size: 2.1mm; }
.red .cab h1 { margin-top: 6mm; font-size: 19.5mm; line-height: .96; letter-spacing: -.035em; }
.red .cab h1 b { display: block; color: var(--coral); }
.red .tarjeta { position: absolute; left: 10mm; right: 10mm; top: 104mm; height: 62mm; display: flex; align-items: center; justify-content: center;
                background: var(--blanco); border: .25mm solid var(--borde); border-radius: 5mm; }
.red .tarjeta .qr { flex: none; border-radius: 2mm; }
.red .pie-cor { position: absolute; left: -2mm; right: -2mm; bottom: -2mm; height: 25mm; background: var(--coral); padding: 0 12mm 2mm; display: flex; align-items: center; justify-content: space-between; }
.red .pie-cor p { font: 700 5.6mm/1 var(--display); letter-spacing: -.02em; }

/* Cartel A3 */
.demo .top { position: absolute; left: 24mm; right: 24mm; top: 24mm; display: flex; justify-content: space-between; align-items: center; padding-bottom: 14mm; border-bottom: .5mm solid var(--o-borde); }
.demo .top .ceja { font-size: 5mm; }
.demo h1 { position: absolute; left: 24mm; top: 92mm; font-size: 30mm; line-height: 1.04; }
.demo h1 b { display: block; color: var(--coral); }
.demo .reloj { position: absolute; right: 24mm; top: 86mm; }
.demo .bloque { position: absolute; left: -1mm; right: -1mm; bottom: -1mm; height: 220mm; background: var(--coral); display: flex; flex-direction: column; align-items: center; justify-content: center; }
.demo .bloque .qr { border-radius: 8mm; }
.demo .bloque p { margin-top: 10mm; font: 600 13mm/1 var(--ui); letter-spacing: -.01em; }
"""


def css():
    return CSS.replace('@F', FUENTES.as_uri())


# ---------------------------------------------------------------- hojas y marcas de corte

def hoja(ancho, alto, piezas, pie=None):
    """Hoja a tamaño real. Cada pieza: x, y, w, h (corte), html, clase, forma (rect|circulo|redondo), sangrado."""
    divs, lineas, contornos, pliegues = [], [], [], []
    xs, ys = set(), set()
    for p in piezas:
        x, y, w, h = p['x'], p['y'], p['w'], p['h']
        b = p.get('sangrado', 2)
        forma = p.get('forma', 'rect')
        radio = p.get('radio', 0)
        estilo = f'left:{x - b}mm;top:{y - b}mm;width:{w + 2 * b}mm;height:{h + 2 * b}mm;padding:{b}mm;'
        if forma == 'redondo':
            estilo += f'border-radius:{radio + b}mm;'
        clases = f"pieza {p.get('clase', '')} {'circulo' if forma == 'circulo' else ''} {'libre' if p.get('libre') else ''}"
        divs.append(f'<div class="{clases}" style="{estilo}"><div class="area">{p["html"]}</div></div>')
        if forma == 'rect':
            xs |= {x, x + w}
            ys |= {y, y + h}
            for py in p.get('pliegues', []):
                pliegues.append(y + py)
        elif forma == 'circulo':
            contornos.append(f'<circle cx="{x + w / 2}" cy="{y + h / 2}" r="{w / 2}"/>')
        else:
            contornos.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radio}"/>')
    rects = [p for p in piezas if p.get('forma', 'rect') == 'rect']
    if rects:
        x0 = min(p['x'] for p in rects); x1 = max(p['x'] + p['w'] for p in rects)
        y0 = min(p['y'] for p in rects); y1 = max(p['y'] + p['h'] for p in rects)

        def segmento(a, b, fijo, vertical, punteado=False):
            if b - a < 1.5:
                return
            clase = ' class="pl"' if punteado else ''
            if vertical:
                lineas.append(f'<line{clase} x1="{fijo}" y1="{a}" x2="{fijo}" y2="{b}"/>')
            else:
                lineas.append(f'<line{clase} x1="{a}" y1="{fijo}" x2="{b}" y2="{fijo}"/>')

        for x in sorted(xs):
            segmento(max(1.5, y0 - 9), y0 - 3.5, x, True)
            segmento(y1 + 3.5, min(alto - 1.5, y1 + 9), x, True)
        for y in sorted(ys):
            segmento(max(1.5, x0 - 9), x0 - 3.5, y, False)
            segmento(x1 + 3.5, min(ancho - 1.5, x1 + 9), y, False)
        for y in pliegues:
            segmento(max(1.5, x0 - 9), x0 - 3.5, y, False, True)
            segmento(x1 + 3.5, min(ancho - 1.5, x1 + 9), y, False, True)
    marcas = (f'<svg class="marcas" viewBox="0 0 {ancho} {alto}" style="width:{ancho}mm;height:{alto}mm">'
              f'<g stroke="#2E2E2E" stroke-width=".2" fill="none">{"".join(lineas)}</g>'
              f'<g stroke="#9A9A9A" stroke-width=".2" fill="none">{"".join(contornos)}</g>'
              '<style>.pl{stroke-dasharray:1 1}</style></svg>')
    texto_pie = f'<div class="pie" style="bottom:{pie[1]}mm">{pie[0]}</div>' if pie else ''
    return f'<section class="hoja" style="width:{ancho}mm;height:{alto}mm">{"".join(divs)}{marcas}{texto_pie}</section>'


def plegado(w, hp, sup, sup_clase, inf, inf_clase, girar_sup, b=2):
    """Dos paneles unidos por el pliegue (y = hp). El que se gira 180° queda derecho al doblar."""
    def panel(html, clase, top, exterior_arriba, girado):
        arriba = exterior_arriba != girado
        pad = f'{b if arriba else 0}mm {b}mm {0 if arriba else b}mm {b}mm'
        giro = 'transform:rotate(180deg);' if girado else ''
        return (f'<div class="panel {clase}" style="left:-{b}mm;top:{top}mm;width:{w + 2 * b}mm;height:{hp + b}mm;padding:{pad};{giro}">'
                f'<div class="area" style="width:{w}mm;height:{hp}mm">{html}</div></div>')
    return panel(sup, sup_clase, -b, True, girar_sup) + panel(inf, inf_clase, hp, False, not girar_sup)


def documento(titulo, ancho, alto, hojas, extra_css=''):
    return (f'<!doctype html><html lang="es"><head><meta charset="utf-8"><title>{titulo}</title>'
            f'<style>{css()}@page {{ size: {ancho}mm {alto}mm; margin: 0; }}{extra_css}</style></head>'
            f'<body>{"".join(hojas)}</body></html>')


# ---------------------------------------------------------------- piezas

def ident(variante):
    if variante == 'osc':
        return ('ident osc', logo('osc', 5.2)
                + f'<p class="nom d"><b>{NOMBRE}</b>{APELLIDO}</p>'
                + f'<span class="ceja solida">{ROL}</span>'
                + reloj_linea(25, .45, relleno='var(--coral)'))
    if variante == 'cla':
        return ('ident cla', logo('cla', 5.2)
                + f'<p class="nom d"><b>{NOMBRE}</b>{APELLIDO}</p>'
                + f'<span class="ceja tinta">{ROL}</span>'
                + reloj_linea(25, .45, relleno='var(--coral)'))
    return ('ident cla', logo('cla', 5.2)
            + '<span class="ceja tinta arriba">Equipo SON</span>'
            + '<div class="escribir"></div>'
            + reloj_linea(25, .45, relleno='var(--coral)'))


def hoja_identificadores():
    variantes = ['osc'] * 4 + ['cla'] * 2 + ['vacio'] * 2
    piezas = []
    for i, v in enumerate(variantes):
        clase, html = ident(v)
        piezas.append(dict(x=11 + (i % 2) * 98, y=22 + (i // 2) * 63, w=90, h=55, clase=clase, html=html))
    return hoja(210, 297, piezas, ('SON · Identificador de solapa 9 × 5,5 cm · Imprimir al 100 % · Cortar por las marcas', 10))


def credencial():
    frente = (f'<div class="top">{logo("osc", 7)}<span class="ceja borde">{ANIO}</span></div>'
              f'<div class="cuerpo"><span class="ceja">{EVENTO}</span>'
              f'<p class="nom d"><b>{NOMBRE}</b>{APELLIDO}</p><p class="rol">{ROL} · SON</p></div>'
              f'<div class="circ">{reloj(20, "var(--tinta)")}</div>'
              f'<span class="web">{WEB}</span>')
    dorso = (f'<div class="centro"><h2 class="d">Probalo<b>en vivo.</b></h2>{qr(58)}<p class="web">{WEB}</p></div>'
             f'{logo("cla", 5)}')
    html = plegado(100, 140, frente, 'cred osc', dorso, 'dorso cla', girar_sup=False)
    pieza = dict(x=55, y=8.5, w=100, h=280, sangrado=0, libre=True, html=html, pliegues=[140])
    return hoja(210, 297, [pieza])


def hoja_chapas():
    disenos = [
        ('osc', f'<div class="centro">{reloj(26)}</div>'),
        ('cor', f'<div class="centro">{logo("tinta", 11.5)}</div>'),
        ('cla', f'<div class="centro">{reloj(7, extra="margin-bottom:3mm")}<p class="uno d">Del campo<b>al informe</b></p></div>'),
        ('osc', '<div class="centro"><p class="kpi">100%</p><p class="kpi-l">sincronizado</p></div>'),
        ('oro', f'<div class="centro"><div class="ok">{TILDE}</div><p class="sin">Sin papel.</p></div>'),
        ('bla', f'<div class="centro"><p class="sup">Probalo</p>{qr(28)}<p class="peq">{WEB}</p></div>'),
    ]
    piezas = []
    for i, (clase, html) in enumerate(disenos):
        piezas.append(dict(x=30 + (i % 2) * 80, y=24 + (i // 2) * 84, w=70, h=70, forma='circulo', sangrado=1.5,
                           clase=f'chapa {clase}', html=html))
    return hoja(210, 297, piezas, ('Chapas de 58 mm · Recortar por el círculo gris (70 mm) · Imprimir al 100 %', 14))


def hoja_stickers():
    s = []

    def add(x, y, w, h, clase, html, forma='redondo', radio=None):
        s.append(dict(x=x, y=y, w=w, h=h, clase=clase, html=html, forma=forma, sangrado=1.5,
                      radio=h / 2 if radio is None else radio))

    add(14, 14, 60, 60, 'osc', f'<div class="centro">{reloj(30)}</div>', 'circulo')
    add(80, 14, 60, 60, 'cor', f'<div class="centro">{logo("tinta", 11.5)}</div>', 'circulo')
    add(148, 21.5, 45, 45, 'oro', '<div class="centro chapa"><div class="ok" style="width:9mm;height:9mm;margin-bottom:2mm">'
        f'{TILDE}</div><p class="sin" style="font-size:6mm">Sin papel.</p></div>', 'circulo')
    add(14, 84, 86, 28, 'osc', f'<div class="centro">{logo("osc", 10)}</div>')
    add(110, 84, 86, 28, 'cla', '<div class="centro"><p class="d stk-linea">Del campo <b>al informe</b></p></div>')
    add(14, 122, 88, 54, 'cor', f'<div class="stk-checks"><div>{TILDE}Checklist</div><div>{TILDE}Fotos y firma</div><div>{TILDE}Informe PDF</div></div>', radio=7)
    add(108, 122, 88, 54, 'osc', f'<div class="stk-pin"><div class="ico">{PIN}</div><p class="d">Ya sé dónde<b>está el técnico.</b></p></div>', radio=7)
    add(14, 186, 45, 45, 'cla', f'<div class="centro">{reloj(6, extra="margin-bottom:2mm")}<p class="d" style="font-size:5.4mm;line-height:1.05">Hecho en<br><b>Córdoba</b></p></div>', 'circulo')
    add(66, 186, 45, 45, 'bla', f'<div class="centro">{qr(31)}</div>', 'circulo')
    for i in range(6):
        clase, color = ('osc', 'var(--coral)') if i % 2 == 0 else ('cor', 'var(--tinta)')
        add(120 + (i % 3) * 26, 186 + (i // 3) * 26, 22, 22, clase, f'<div class="centro">{reloj(11, color)}</div>', 'circulo')
    add(14, 246, 182, 26, 'osc', '<div class="centro"><p class="d stk-linea" style="font-size:6.4mm">Toda tu operación, <b class="coral">en un único ecosistema</b></p></div>')
    return hoja(210, 297, s, ('Stickers · Imprimir en papel autoadhesivo (obra o vinilo) al 100 % · Recortar por el contorno gris', 10))


def hoja_tarjetas():
    frente = f'{logo("osc", 9)}<div class="circ"></div>'
    dorso = (f'<p class="nom d"><b>{NOMBRE}</b> {APELLIDO}</p><p class="rol">{ROL} · SON</p>'
             f'{reloj(5)}'
             f'<p class="datos">{CORREO}<br>{WEB}<br><span>{CIUDAD}</span></p>{qr(21)}')
    hojas = []
    for clase, html, pie in (('tarj-f osc', frente, 'Tarjetas 9 × 5 cm · Frente (hoja 1) · Imprimir doble faz al 100 %, girando por el borde largo'),
                             ('tarj-d cla', dorso, 'Tarjetas 9 × 5 cm · Dorso (hoja 2)')):
        piezas = [dict(x=11 + (i % 2) * 98, y=13 + (i // 2) * 55, w=90, h=50, clase=clase, html=html) for i in range(10)]
        hojas.append(hoja(210, 297, piezas, (pie, 2)))
    return hojas


def cartel_mesa():
    gancho = (f'{logo("osc", 8)}'
              '<h2 class="d">¿Sabés qué pasa con tu equipo técnico <b>cuando sale a la calle?</b></h2>'
              f'<span class="ceja">{EVENTO}</span>'
              f'<div class="qrbox">{qr(32)}<span>{WEB}</span></div>')
    probalo = (f'{qr(66)}<div><h2>Probalo<br>en vivo.</h2><p class="web">{WEB}</p>{logo("tinta", 8)}</div>')
    html = plegado(194, 136, gancho, 'mesa-gancho osc', probalo, 'mesa-qr cor', girar_sup=True)
    pieza = dict(x=8, y=12.5, w=194, h=272, sangrado=0, libre=True, html=html, pliegues=[136])
    return hoja(210, 297, [pieza], ('Cartel de mesa · Cartulina A4 · Cortar, doblar por la línea punteada y parar en forma de carpa', 3.5))


def volante():
    cambio = [('Planillas en papel', 'Checklists en el celular'),
              ('«¿Dónde está el técnico?»', 'Llegada validada por GPS'),
              ('Informes que tardan días', 'Informe PDF al instante')]
    filas = ''.join(f'<div><span>{a}</span>{FLECHA}<span>{b}</span></div>' for a, b in cambio)
    pilares = [('01', 'Panel web de administración', 'Oficina'), ('02', 'App móvil en terreno', 'Terreno'),
               ('03', 'Calidad y cierre automático', 'Cliente')]
    cols = ''.join(f'<div class="pilar"><p class="n">{n}</p><h3>{t}</h3><span class="ceja">{e}</span></div>' for n, t, e in pilares)
    html = (f'<div class="cab"><div class="cab-top">{logo("osc", 6)}<span class="ceja borde">Gestión en campo</span></div>'
            '<h1>¿Sabés realmente qué pasa con tu equipo técnico <em>cuando sale a la calle?</em></h1></div>'
            f'<div class="cuerpo"><p class="eti">Todo en un mismo ecosistema</p><div class="pilares">{cols}</div>'
            f'<p class="eti" style="margin-top:6mm">Qué cambia</p><div class="cambio">{filas}</div></div>'
            f'<div class="pie-cor">{qr(26)}<div><h2>Probalo en vivo.</h2><p>{WEB}</p></div></div>')
    piezas = [dict(x=8.5 + i * 144, y=7, w=136, h=196, clase='vol cla', html=html) for i in range(2)]
    return hoja(297, 210, piezas)


def qr_url(url, tamano):
    """QR armado en el momento (segno), con el mismo estilo que el del afiche."""
    import segno
    codigo = segno.make(url, error='m')
    filas = codigo.matrix
    n = len(filas)
    cuadros = ''.join(f'M{x} {y}h1v1h-1z' for y, fila in enumerate(filas) for x, v in enumerate(fila) if v)
    return (f'<svg class="qr" viewBox="-2 -2 {n + 4} {n + 4}" shape-rendering="crispEdges" role="img" aria-label="Código QR"'
            f' style="width:{tamano}mm;height:{tamano}mm"><rect x="-2" y="-2" width="{n + 4}" height="{n + 4}" fill="#FFFFFF"/>'
            f'<path fill="#2E2E2E" d="{cuadros}"/></svg>')


# Página con los botones de Instagram, Facebook y LinkedIn (src/backend/presentacion/redes/index.html).
URL_REDES = 'https://sonoperation.com/redes'


def volante_redes():
    html = (f'<div class="cab"><div class="cab-top">{logo("osc", 6)}<span class="ceja borde">Redes</span></div>'
            '<h1 class="d">¡Seguinos en<b>nuestras<br>redes!</b></h1></div>'
            f'<div class="tarjeta">{qr_url(URL_REDES, 54)}</div>'
            f'<div class="pie-cor"><p>{URL_REDES.removeprefix("https://")}</p>{reloj(11, "var(--tinta)")}</div>')
    piezas = [dict(x=8.5 + i * 144, y=7, w=136, h=196, clase='red cla', html=html) for i in range(2)]
    return hoja(297, 210, piezas)


def cartel_demo():
    html = (f'<div class="top">{logo("osc", 17)}<span class="ceja borde punto">Demo en vivo</span></div>'
            '<h1 class="d">Escaneá y<b>probalo.</b></h1>'
            + reloj_linea(64, 1, relleno='rgba(255,97,71,.18)')
            + f'<div class="bloque">{qr(150)}<p>{WEB}</p></div>')
    return hoja(297, 420, [dict(x=0, y=0, w=297, h=420, sangrado=0, clase='demo osc', html=html)])


def pantalla_espera():
    return f'''<!doctype html><html lang="es"><head><meta charset="utf-8"><style>{css()}
html, body {{ width: 1920px; height: 1080px; overflow: hidden; }}
.pe {{ position: relative; width: 1920px; height: 1080px; background: var(--tinta); color: #fff; overflow: hidden; }}
.pe .logo {{ position: absolute; left: 120px; top: 110px; height: 64px; }}
.pe .ceja {{ position: absolute; right: 120px; top: 118px; font-size: 18px; }}
.pe .linea {{ position: absolute; left: 120px; right: 120px; top: 232px; height: 2px; background: var(--o-borde); }}
.pe h1 {{ position: absolute; left: 120px; top: 330px; width: 1000px; font: 700 92px/1.04 var(--display); letter-spacing: -2px; }}
.pe h1 em {{ font-style: normal; color: var(--coral); }}
.pe .web {{ position: absolute; left: 120px; bottom: 110px; font: 500 30px/1 var(--ui); color: var(--o-t2); }}
.pe .circ {{ position: absolute; left: 1250px; top: 330px; width: 1100px; height: 1100px; border-radius: 50%; background: var(--coral); }}
.pe .qrbox {{ position: absolute; left: 1330px; top: 410px; text-align: center; }}
.pe .qrbox .qr {{ border-radius: 28px; }}
.pe .qrbox p {{ margin-top: 28px; font: 700 48px/1 var(--display); color: var(--tinta); letter-spacing: -1px; }}
</style></head><body><div class="pe">
<img class="logo" src="{LOGO['osc']}" alt="SON"><span class="ceja borde">{EVENTO} · {ANIO}</span><div class="linea"></div>
<h1>¿Sabés realmente qué pasa con tu equipo técnico <em>cuando sale a la calle?</em></h1>
<span class="web">{WEB}</span>
<div class="circ"></div><div class="qrbox">{qr(110).replace('width:110mm;height:110mm', 'width:400px;height:400px')}<p>Probalo en vivo.</p></div>
</div></body></html>'''


# ---------------------------------------------------------------- exportar

def navegadores():
    encontrados = [str(ruta) for ruta in NAVEGADORES if ruta.exists()]
    if not encontrados:
        raise SystemExit('No encontré Edge ni Chrome para exportar los PDF.')
    return encontrados


def exportar(html, destino, tmp, captura=None):
    origen = tmp / (destino.stem + '.html')
    origen.write_text(html, encoding='utf-8')
    temporal = tmp / ('_' + destino.name)
    # Algunas versiones de Edge terminan sin escribir el archivo: si pasa, se prueba con el siguiente navegador.
    for i, nav in enumerate(navegadores()):
        args = [nav, '--headless=new', '--disable-gpu', f'--user-data-dir={tmp / f"perfil{i}"}', '--hide-scrollbars']
        if captura:
            args += [f'--window-size={captura[0]},{captura[1]}', f'--screenshot={temporal}']
        else:
            args += ['--no-pdf-header-footer', f'--print-to-pdf={temporal}']
        subprocess.run(args + [origen.as_uri()], check=True, capture_output=True, timeout=120)
        if temporal.exists():
            break
    else:
        raise SystemExit(f'Ningún navegador pudo exportar {destino.name}.')
    destino.parent.mkdir(parents=True, exist_ok=True)
    # Se escribe aparte y después se reemplaza: si el PDF está abierto en un visor, no pisa a medias.
    os.replace(temporal, destino)
    print('  ', destino.relative_to(RAIZ))


PIEZAS = [
    ('01-identificador-solapa-9x5,5.pdf', lambda: documento('SON — Identificadores', 210, 297, [hoja_identificadores()])),
    ('02-credencial-colgante-10x14.pdf', lambda: documento('SON — Credencial', 210, 297, [credencial()])),
    ('03-chapas-58mm.pdf', lambda: documento('SON — Chapas', 210, 297, [hoja_chapas()])),
    ('04-stickers-A4.pdf', lambda: documento('SON — Stickers', 210, 297, [hoja_stickers()])),
    ('05-tarjetas-9x5.pdf', lambda: documento('SON — Tarjetas', 210, 297, hoja_tarjetas())),
    ('06-cartel-de-mesa-A4.pdf', lambda: documento('SON — Cartel de mesa', 210, 297, [cartel_mesa()])),
    ('07-volantes-2xA4.pdf', lambda: documento('SON — Volantes', 297, 210, [volante()])),
    ('08-cartel-probalo-A3.pdf', lambda: documento('SON — Cartel demo A3', 297, 420, [cartel_demo()])),
    ('08-cartel-probalo-A4.pdf', lambda: documento('SON — Cartel demo A4', 210, 297, [cartel_demo()], '.hoja { zoom: 0.70707; }')),
    ('09-pantalla-de-espera-1920x1080.png', pantalla_espera),
    ('10-volantes-redes-2xA4.pdf', lambda: documento('SON — Volantes de redes', 297, 210, [volante_redes()])),
]

if __name__ == '__main__':
    # Sin argumentos arma todo; con argumentos, solo las piezas cuyo nombre los contenga (ej: "redes", "07").
    import sys
    filtros = sys.argv[1:]
    tmp = Path(tempfile.mkdtemp(prefix='son-merch-'))
    try:
        for nombre, armar in PIEZAS:
            if filtros and not any(f in nombre for f in filtros):
                continue
            captura = (1920, 1080) if nombre.endswith('.png') else None
            exportar(armar(), SALIDA / nombre, tmp, captura=captura)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print('Listo:', SALIDA)
