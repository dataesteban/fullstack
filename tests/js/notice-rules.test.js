// Tipos de aviso según la respuesta. Ejecutar: node --test tests/js
const test = require('node:test');
const assert = require('node:assert');
const { describeError } = require('../../resources/js/modules/notice-rules');

const answer = (status, data) => describeError({ response: { status, data } });

test('una petición sin respuesta es falta de conexión', () => {
    assert.deepStrictEqual(
        describeError({ request: {} }),
        { kind: 'offline', message: 'No hay conexión con el servidor.' },
    );
});

test('un error del propio código no se informa como falta de conexión', () => {
    assert.strictEqual(describeError(new TypeError('x is undefined')).kind, 'server');
});

test('401 y 419 son sesión terminada', () => {
    [401, 419].forEach((status) => assert.deepStrictEqual(
        answer(status, { message: 'Unauthenticated.' }),
        { kind: 'session', message: 'Su sesión terminó. Ingrese de nuevo.' },
    ));
});

test('422 pide revisar los campos, o da el motivo si no hay campos', () => {
    assert.strictEqual(answer(422, { errors: { a: ['x'] } }).message, 'Revise los campos marcados.');
    assert.strictEqual(answer(422, { error: 'Registre un parámetro.' }).message, 'Registre un parámetro.');
});

test('403, 404 y 409 explican el motivo sin texto técnico', () => {
    assert.deepStrictEqual(answer(409, { error: 'Tiene muestras.' }), { kind: 'rule', message: 'Tiene muestras.' });
    const missing = answer(404, { message: 'No query results for model [App\\x]' });
    assert.strictEqual(missing.message, 'El registro ya no existe. Recargue la página.');
});

test('5xx es genérico y lleva el código de soporte', () => {
    assert.deepStrictEqual(
        answer(500, { error: 'SQLSTATE', idError: 'ab12cd' }),
        { kind: 'server', message: 'Tuvimos un problema. Intente de nuevo. Código de soporte: ab12cd.' },
    );
    assert.strictEqual(answer(502, {}).message, 'Tuvimos un problema. Intente de nuevo.');
});
