// La carpeta de cada cliente muestra TODO lo que tiene (no solo los PDF), también lo de sus
// subcarpetas, sin dejar pedir archivos de afuera de la carpeta. No usa base de datos ni internet.
const fs = require('fs');
const os = require('os');
const path = require('path');

// Todo lo temporal va a una carpeta propia que se borra al final.
const temporal = fs.mkdtempSync(path.join(os.tmpdir(), 'son-carpetas-'));
process.env.STORAGE_DIR = path.join(temporal, 'storage');

const { listarArchivos, archivoDeCarpeta, rutaRelativaValida } = require('../src/informes');
const { guardarCatalogo, archivosUnidos, carpetasUnidas, buscarEnCatalogo, pedirArchivo, recibirArchivo } = require('../src/catalogo_agente');

let fallos = 0;
function paso(nombre, ok, detalle) {
    if (!ok) fallos++;
    console.log(`${ok ? 'OK   ' : 'FALLA'} ${nombre}${!ok && detalle ? ` -> ${detalle}` : ''}`);
}

try {
    // Una carpeta de clientes como la de la empresa.
    const base = path.join(temporal, 'clientes');
    const cliente = path.join(base, 'ACERBON_SRL');
    fs.mkdirSync(path.join(cliente, 'Fotos', '2026'), { recursive: true });
    for (const [ruta, texto] of [
        ['Informe 2026-11.pdf', '%PDF-1.4'],
        ['Presupuesto firmado.docx', 'word'],
        ['Mediciones.xlsx', 'excel'],
        ['Plano.dwg', 'plano'],
        ['Fotos/frente.jpg', 'foto'],
        ['Fotos/2026/extintor.png', 'foto'],
        ['desktop.ini', 'sistema'],
        ['Thumbs.db', 'sistema'],
        ['~$Presupuesto firmado.docx', 'temporal de Office'],
        ['.oculto', 'oculto'],
    ]) fs.writeFileSync(path.join(cliente, ...ruta.split('/')), texto);
    fs.writeFileSync(path.join(base, 'afuera.txt'), 'no es de ningún cliente');

    const archivos = listarArchivos(cliente).sort();
    paso(
        'Lista todos los archivos, no solo los PDF, y también los de las subcarpetas',
        JSON.stringify(archivos) === JSON.stringify(['Fotos/2026/extintor.png', 'Fotos/frente.jpg', 'Informe 2026-11.pdf', 'Mediciones.xlsx', 'Plano.dwg', 'Presupuesto firmado.docx']),
        JSON.stringify(archivos)
    );
    paso('Esconde los archivos de sistema, ocultos y temporales de Office', !archivos.some((a) => /desktop|thumbs|~\$|oculto/i.test(a)));

    paso('Abre un Word de la carpeta del cliente', archivoDeCarpeta(base, 'ACERBON_SRL', 'Presupuesto firmado.docx') === path.join(cliente, 'Presupuesto firmado.docx'));
    paso('Abre una foto de una subcarpeta', archivoDeCarpeta(base, 'ACERBON_SRL', 'Fotos/2026/extintor.png') === path.join(cliente, 'Fotos', '2026', 'extintor.png'));
    paso('No deja salir de la carpeta del cliente con ".."', archivoDeCarpeta(base, 'ACERBON_SRL', '../afuera.txt') === null);
    paso('No deja usar barras invertidas', archivoDeCarpeta(base, 'ACERBON_SRL', `..${String.fromCharCode(92)}afuera.txt`) === null);
    paso('No deja usar una unidad de Windows', archivoDeCarpeta(base, 'ACERBON_SRL', 'C:/Windows/win.ini') === null);
    paso('No deja abrir archivos de sistema', !rutaRelativaValida('desktop.ini') && !rutaRelativaValida('Fotos/Thumbs.db'));

    // Modo agente: el servidor en la nube guarda lo que el agente le cuenta.
    const guardadas = guardarCatalogo([
        { nombre: 'ACERBON_SRL', archivos: [...archivos, '../afuera.txt', 'desktop.ini', 'a//b.pdf'] },
    ]);
    paso('Guarda el catálogo del agente', guardadas === 1);
    const unidos = archivosUnidos('ACERBON SRL', null).map((a) => a.nombre).sort();
    paso('El catálogo guarda todos los archivos que manda el agente', JSON.stringify(unidos) === JSON.stringify(archivos), JSON.stringify(unidos));
    paso('El catálogo descarta rutas peligrosas o de sistema', !unidos.includes('../afuera.txt') && !unidos.includes('desktop.ini') && !unidos.includes('a//b.pdf'));
    paso('La carpeta cuenta todos sus archivos', carpetasUnidas(new Map())[0].cantidad === archivos.length);
    const enDisco = buscarEnCatalogo('ACERBON SRL', 'Fotos/frente.jpg');
    paso('Encuentra una foto de una subcarpeta para pedírsela al agente', enDisco && enDisco.carpeta === 'ACERBON_SRL' && enDisco.archivo === 'Fotos/frente.jpg');
    paso('No pide al agente algo que no está en el catálogo', buscarEnCatalogo('ACERBON SRL', '../afuera.txt') === null);

    const id = pedirArchivo('ACERBON_SRL', 'Fotos/frente.jpg');
    paso('Recibe del agente un archivo que no es PDF', recibirArchivo(id, Buffer.from('imagen')) === 'ok');
    const idPdf = pedirArchivo('ACERBON_SRL', 'Informe 2026-11.pdf');
    paso('Un ".pdf" que no es un PDF de verdad se rechaza', recibirArchivo(idPdf, Buffer.from('no soy un pdf')) === 'formato');
} finally {
    fs.rmSync(temporal, { recursive: true, force: true });
}

console.log(fallos ? `\nRESULTADO: ${fallos} fallo(s)` : '\nRESULTADO: todo OK');
process.exit(fallos ? 1 : 0);
