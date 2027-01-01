// Cuándo una respuesta 200 no es la que se pidió. Sin DOM, para poder probarlo con node.
// El navegador sigue las redirecciones solo: sin esto, el ingreso devuelto parecería un éxito.
const JSON_TYPE = 'application/json';
const NO_CONTENT = 204;

/**
 * Estado con el que tratar la respuesta: 0 si es la esperada, 401 si llevó al ingreso y 500 si es otra cosa.
 * Las descargas (blob) comprueban su propio tipo.
 */
function findRejectionStatus({ requestedUrl, finalUrl, accept, responseType, status, contentType }) {
    const wasRedirected = Boolean(finalUrl) && new URL(finalUrl).pathname !== new URL(requestedUrl).pathname;
    if (wasRedirected && new URL(finalUrl).pathname.endsWith('/login')) {
        return 401;
    }
    if (status === NO_CONTENT) {
        return 0;
    }
    if (wasRedirected) {
        return 500;
    }
    if (responseType === 'blob') {
        return 0;
    }
    const expected = String(accept).startsWith('text/html') ? 'text/html' : JSON_TYPE;

    return String(contentType).startsWith(expected) ? 0 : 500;
}

module.exports = { findRejectionStatus };
