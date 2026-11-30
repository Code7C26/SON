# Pasa el video de la landing (16:9) a un Reel vertical 1080x1920 para Instagram / Facebook:
# fondo de marca, título arriba, el video al centro, subtítulos de la voz y el botón "Pida su demo".
# Todo lo que se lee queda entre y=300 y y=1620: así no lo tapa la interfaz de Reels ni el recorte 4:5 del feed.
# Uso (desde la raíz del repo):  python src/tools/reel_landing.py
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from play_store_graficos import fuente, texto_mixto, ancho_mixto, CANVAS, TINTA, CORAL, BLANCO, GRIS, RAIZ  # noqa: E402
from redes_graficos import eyebrow, flecha  # noqa: E402

VIDEO = RAIZ / 'src' / 'backend' / 'presentacion' / 'medios' / 'demostracion.mp4'
PROYECTO = RAIZ / 'src' / 'video-presentacion'
SALIDA = RAIZ / 'assets' / 'redes' / 'reels'

ANCHO, ALTO = 1080, 1920
VX, VY, VW, VH = 24, 600, 1032, 580   # el video, con esquinas redondeadas
RADIO = 32
SUB_Y = 1206                           # subtítulos
CTA_Y = 1432                           # botón
MAX_RENGLON = 30


def fondo():
    lienzo = Image.new('RGBA', (ANCHO, ALTO), CANVAS + (255,))
    eyebrow(lienzo, 88, 316, 'GESTIÓN OPERATIVA EN TERRENO')
    d = ImageDraw.Draw(lienzo)
    y = 400
    for partes in ([('Una visita,', False)], [('de punta a punta', True)]):
        texto_mixto(d, 88, y, partes, 72, TINTA, tracking=-1.5)
        y += 82
    # Sombra suave detrás del video
    sombra = Image.new('RGBA', lienzo.size, (0, 0, 0, 0))
    ImageDraw.Draw(sombra).rounded_rectangle((VX, VY + 10, VX + VW, VY + VH + 10), RADIO, fill=(0, 0, 0, 22))
    from PIL import ImageFilter
    lienzo.alpha_composite(sombra.filter(ImageFilter.GaussianBlur(24)))
    # Botón "Pida su demo" (coral con texto tinta) + sitio
    letra = fuente('Inter-SemiBold.ttf', 36)
    alto = 112
    ancho = letra.getlength('Pida su demo') + 64 + alto - 8
    x0 = 88
    d.rounded_rectangle((x0, CTA_Y, x0 + ancho, CTA_Y + alto), alto / 2, fill=CORAL)
    d.text((x0 + 34, CTA_Y + 33), 'Pida su demo', font=letra, fill=TINTA)
    r = (alto - 12) / 2
    cx, cy = x0 + ancho - 6 - r, CTA_Y + alto / 2
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=TINTA)
    flecha(d, cx, cy, r * 0.42, BLANCO, ancho_linea=6)
    d.text((x0 + ancho + 32, CTA_Y + 38), 'sonoperation.com', font=fuente('Inter-SemiBold.ttf', 32), fill=TINTA)
    return lienzo


def mascara(ruta):
    m = Image.new('L', (VW, VH), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, VW - 1, VH - 1), RADIO, fill=255)
    m.convert('RGB').save(ruta)


def frases():
    """Palabras de la voz ubicadas en la línea de tiempo del video (según los clips <audio> de index.html)."""
    palabras = json.loads((PROYECTO / 'assets' / 'voz-nueva' / 'palabras.json').read_text(encoding='utf-8'))
    html = (PROYECTO / 'index.html').read_text(encoding='utf-8')
    clips = []
    for m in re.finditer(r'<audio id="voz-[^"]+"[^>]*?data-start="([\d.]+)" data-media-start="([\d.]+)" data-duration="([\d.]+)"', html):
        clips.append(tuple(float(v) for v in m.groups()))
    ubicadas = []
    for p in palabras:
        for inicio, media, dur in clips:
            if media - 0.05 <= p['inicio'] < media + dur:
                ubicadas.append((p['palabra'], inicio + p['inicio'] - media, inicio + p['fin'] - media))
                break
    # Corrección de la transcripción automática ("agente" es "Agende" en la voz).
    ubicadas = [({'agente': 'Agende'}.get(w, w), a, b) for w, a, b in ubicadas]
    # Cortar en frases por puntuación o silencio; una frase muy corta ("Al", "SON,") se une con la siguiente.
    grupos, actual = [], []
    for w, a, b in ubicadas:
        if actual and a - actual[-1][2] > 0.45 and len(' '.join(x[0] for x in actual)) > 5:
            grupos.append(actual)
            actual = []
        actual.append((w, a, b))
        if w[-1] in '.,?!:;' and len(' '.join(x[0] for x in actual)) > 5:
            grupos.append(actual)
            actual = []
    if actual:
        grupos.append(actual)
    # Una frase de más de dos renglones se parte en mitades parejas.
    partidas = []
    for g in grupos:
        while len(' '.join(x[0] for x in g)) > 2 * MAX_RENGLON:
            corte = min(range(1, len(g)), key=lambda k: abs(len(' '.join(x[0] for x in g[:k])) - len(' '.join(x[0] for x in g)) / 2))
            partidas.append(g[:corte])
            g = g[corte:]
        partidas.append(g)
    salida = []
    for j, g in enumerate(partidas):
        inicio = g[0][1]
        fin = g[-1][2] + 0.35
        if j + 1 < len(partidas):
            fin = min(fin, partidas[j + 1][0][1])
        salida.append((' '.join(x[0] for x in g).replace(', Agende', '. Agende'), inicio, fin))
    return salida


def renglones(texto):
    """Uno o dos renglones parejos."""
    if len(texto) <= MAX_RENGLON:
        return [texto]
    palabras = texto.split()
    k = min(range(1, len(palabras)), key=lambda k: abs(len(' '.join(palabras[:k])) - len(texto) / 2))
    return [' '.join(palabras[:k]), ' '.join(palabras[k:])]


def subtitulo(texto, ruta):
    im = Image.new('RGBA', (ANCHO, 200), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    letra = fuente('Inter-SemiBold.ttf', 44)
    for i, renglon in enumerate(renglones(texto)):
        d.text((88, 30 + i * 60), renglon, font=letra, fill=TINTA)
    im.save(ruta)


def main():
    SALIDA.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix='reel-son-'))
    fondo().convert('RGB').save(tmp / 'fondo.png')
    mascara(tmp / 'mascara.png')
    subs = frases()
    entradas = ['-loop', '1', '-i', str(tmp / 'fondo.png'), '-i', str(VIDEO), '-loop', '1', '-i', str(tmp / 'mascara.png')]
    filtro = [
        f'[1:v]scale={VW}:{VH},format=rgba[v]',
        '[2:v]format=gray[m]',
        '[v][m]alphamerge[vr]',
        f'[0:v][vr]overlay={VX}:{VY}:shortest=1[b0]',
    ]
    ultimo = 'b0'
    for i, (texto, a, b) in enumerate(subs):  # noqa: B007
        ruta = tmp / f'sub{i:02d}.png'
        subtitulo(texto, ruta)
        entradas += ['-loop', '1', '-i', str(ruta)]
        filtro.append(f"[{ultimo}][{i + 3}:v]overlay=0:{SUB_Y}:enable='between(t,{a:.2f},{b:.2f})'[b{i + 1}]")
        ultimo = f'b{i + 1}'
    destino = SALIDA / 'SON-reel-1080x1920.mp4'
    comando = ['ffmpeg', '-v', 'error', '-y', *entradas,
               '-filter_complex', ';'.join(filtro), '-map', f'[{ultimo}]', '-map', '1:a',
               '-c:v', 'libx264', '-preset', 'slow', '-crf', '18', '-pix_fmt', 'yuv420p', '-r', '30',
               '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', '-shortest', str(destino)]
    subprocess.run(comando, check=True)
    # Portada del Reel: el cierre de marca
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', '52', '-i', str(destino), '-frames:v', '1',
                    str(SALIDA / 'SON-reel-portada.png')], check=True)
    for texto, a, b in subs:
        print(f'{a:6.2f}–{b:6.2f}  {texto}')
    print('Listo:', destino)


if __name__ == '__main__':
    main()
