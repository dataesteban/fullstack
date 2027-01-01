// Qué aviso corresponde a cada respuesta. Sin DOM, para poder probarlo con node.
// H4 y H5 usan los mismos tipos y textos.
const SAVED_MESSAGE = 'Los cambios se guardaron.';
const SERVER_MESSAGE = 'Tuvimos un problema. Intente de nuevo.';
const VALIDATION_MESSAGE = 'Revise los campos marcados.';
const SESSION_MESSAGE = 'Su sesión terminó. Ingrese de nuevo.';
const OFFLINE_MESSAGE = 'No hay conexión con el servidor.';

const RULE_MESSAGES = {
    403: 'No tiene permiso para esta acción.',
    405: 'Esa dirección no admite esta acción.',
    404: 'El registro ya no existe. Recargue la página.',
    409: 'La operación entra en conflicto con los datos actuales.',
    429: 'Demasiados intentos. Espere un momento.',
};

/** Aviso {kind, message} para un error de axios; los detalles técnicos nunca se muestran. */
function describeError(error) {
    if (!error.response) {
        // Sin petición no es la red: falló el propio código de la página
        return error.request
            ? { kind: 'offline', message: OFFLINE_MESSAGE }
            : { kind: 'server', message: SERVER_MESSAGE };
    }
    const { status } = error.response;
    const data = error.response.data || {};
    if (status === 401 || status === 419) {
        return { kind: 'session', message: SESSION_MESSAGE };
    }
    if (status >= 500) {
        const code = data.idError ? ` Código de soporte: ${data.idError}.` : '';

        return { kind: 'server', message: SERVER_MESSAGE + code };
    }
    if (status === 413) {
        return { kind: 'validation', message: 'El archivo pesa demasiado.' };
    }
    if (status === 422) {
        return { kind: 'validation', message: data.errors ? VALIDATION_MESSAGE : data.error || VALIDATION_MESSAGE };
    }

    return { kind: 'rule', message: data.error || RULE_MESSAGES[status] || SERVER_MESSAGE };
}

module.exports = { describeError, SAVED_MESSAGE, SERVER_MESSAGE };
