// El PDF que se manda por correo se encuentra aunque el agente ya lo haya pasado a "enviados".
const assert = require('assert');
const fs = require('fs');
const os = require('os');
const path = require('path');
const { leerInforme } = require('../src/campo');

(async () => {
    const raiz = fs.mkdtempSync(path.join(os.tmpdir(), 'son-informe-'));
    const pendientes = path.join(raiz, 'pendientes', 'PRUEBAS APP');
    const enviados = path.join(raiz, 'enviados', 'PRUEBAS APP');
    fs.mkdirSync(pendientes, { recursive: true });
    fs.mkdirSync(enviados, { recursive: true });
    const ruta = path.join(pendientes, 'Informe_orden195.pdf');
    fs.writeFileSync(ruta, '%PDF-1.4 informe');

    // Todavía en "pendientes".
    assert.strictEqual(String(await leerInforme(ruta)), '%PDF-1.4 informe');

    // El agente ya lo copió a la carpeta del cliente y lo pasó a "enviados".
    fs.renameSync(ruta, path.join(enviados, 'Informe_orden195.pdf'));
    assert.strictEqual(String(await leerInforme(ruta)), '%PDF-1.4 informe');

    // No está en ningún lado, o la orden no tiene informe.
    assert.strictEqual(await leerInforme(path.join(pendientes, 'otro.pdf')), null);
    assert.strictEqual(await leerInforme(null), null);

    fs.rmSync(raiz, { recursive: true, force: true });
    console.log('RESULTADO: informe adjunto OK');
})().catch((error) => {
    console.error(error);
    process.exit(1);
});
