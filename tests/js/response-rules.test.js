// Una redirección seguida por el navegador no es un éxito. Ejecutar: node --test tests/js
const test = require('node:test');
const assert = require('node:assert');
const { findRejectionStatus } = require('../../resources/js/modules/response-rules');

const BASE = 'http://lab.test';
const check = (changes) => findRejectionStatus(Object.assign({
    requestedUrl: `${BASE}/sendbasicemail`,
    finalUrl: `${BASE}/sendbasicemail`,
    accept: 'application/json',
    status: 200,
    contentType: 'application/json',
}, changes));

test('la respuesta JSON de lo pedido se acepta', () => {
    assert.strictEqual(check({}), 0);
    assert.strictEqual(check({ status: 204, contentType: undefined }), 0);
});

test('terminar en el ingreso es sesión terminada', () => {
    assert.strictEqual(check({ finalUrl: `${BASE}/login`, contentType: 'text/html' }), 401);
});

test('otra página u otro tipo no son un éxito', () => {
    assert.strictEqual(check({ finalUrl: `${BASE}/home` }), 500);
    assert.strictEqual(check({ contentType: 'text/html; charset=UTF-8' }), 500);
});

test('pedir una página admite HTML y la descarga revisa su propio tipo', () => {
    assert.strictEqual(check({ accept: 'text/html', contentType: 'text/html' }), 0);
    assert.strictEqual(check({ responseType: 'blob', contentType: 'application/pdf' }), 0);
});
