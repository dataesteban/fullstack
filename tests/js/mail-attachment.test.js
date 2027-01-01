// Reglas del adjunto en el navegador. Ejecutar: node --test tests/js
const test = require('node:test');
const assert = require('node:assert');
const { checkAttachment, findForeignResultId, formatSize } = require('../../resources/js/modules/mail-attachment');

const LIMIT = 2 * 1024 * 1024;

test('acepta un PDF dentro del tamaño', () => {
    assert.strictEqual(checkAttachment({ name: 'informe.PDF', size: LIMIT }, LIMIT), '');
});

test('rechaza otro tipo, un vacío y uno de más de 2 MB', () => {
    assert.strictEqual(checkAttachment({ name: 'datos.xlsx', size: 10 }, LIMIT), 'Solo se permiten archivos PDF.');
    assert.strictEqual(checkAttachment({ name: 'vacio.pdf', size: 0 }, LIMIT), 'Solo se permiten archivos PDF.');
    assert.match(checkAttachment({ name: 'a.pdf', size: LIMIT + 1 }, LIMIT), /más de 2 MB/);
});

test('detecta el informe de otro resultado sin molestar con otros nombres', () => {
    assert.strictEqual(findForeignResultId('resultado-36-20261231-1611.pdf', '37'), 36);
    assert.strictEqual(findForeignResultId('resultado-36-20261231-1611.pdf', '36'), null);
    assert.strictEqual(findForeignResultId('informe del acueducto.pdf', '37'), null);
    assert.strictEqual(findForeignResultId('resultado-36-20261231-1611.pdf', ''), null);
});

test('muestra el tamaño en una unidad legible', () => {
    assert.strictEqual(formatSize(500), '1 KB');
    assert.strictEqual(formatSize(1.5 * 1024 * 1024), '1,5 MB');
});
