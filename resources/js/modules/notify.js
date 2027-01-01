// Único módulo de avisos y confirmaciones: para cambiarlo por otra librería basta con este archivo.
const { element, icon } = require('./dom');
const { openDialog } = require('./dialog');
const { describeError, SAVED_MESSAGE, SERVER_MESSAGE } = require('./notice-rules');

const PENDING_KEY = 'h2o-notice';
const VISIBLE_MILLISECONDS = 5000;

// Cada tipo se distingue por color, icono y rótulo. Solo el éxito se cierra solo.
const KINDS = {
    success: { icon: 'check-circle-outline', label: 'Listo' },
    validation: { icon: 'alert-outline', label: 'Falta corregir' },
    rule: { icon: 'alert-octagon-outline', label: 'No se puede' },
    session: { icon: 'logout', label: 'Sesión' },
    server: { icon: 'server-network', label: 'Problema' },
    offline: { icon: 'cloud-off-outline', label: 'Sin conexión' },
};

/** Ingresar en otra pestaña conserva lo escrito en esta; desde el propio ingreso basta recargarlo. */
function buildLoginLink() {
    const attributes = { class: 'btn', href: document.body.dataset.loginUrl };
    if (!window.location.pathname.endsWith('/login')) {
        Object.assign(attributes, { target: '_blank', rel: 'noopener' });
    }

    return element('a', attributes, ['Ingresar']);
}

function buildCloseButton(node) {
    const button = element('button', { type: 'button', class: 'btn icon', 'aria-label': 'Cerrar aviso' }, [icon('close')]);
    button.addEventListener('click', () => node.remove());

    return button;
}

/**
 * El aviso ocupa su propio espacio al comienzo del contenido, así no tapa botones ni títulos.
 * Con una ventana abierta va dentro de ella, o quedaría detrás.
 */
function findHost() {
    return document.querySelector('dialog[open]')
        || document.getElementById('content')
        || document.querySelector('.login .panel')
        || document.body;
}

/** Nunca pinta "undefined": sin texto se usa el base del tipo. */
function show(text, kind = 'success') {
    const message = text || (kind === 'success' ? SAVED_MESSAGE : SERVER_MESSAGE);
    document.querySelectorAll('.toast').forEach((node) => node.remove());
    const isSuccess = kind === 'success';
    const node = element('div', { class: `toast ${kind}`, role: isSuccess ? 'status' : 'alert' });
    findHost().prepend(node);
    const content = [
        icon(KINDS[kind].icon),
        element('span', {}, [element('b', {}, [KINDS[kind].label]), ` ${message}`]),
    ];
    if (kind === 'session') {
        content.push(buildLoginLink());
    }
    if (!isSuccess) {
        content.push(buildCloseButton(node));
    }
    // El contenido entra después de la región, para que el lector de pantalla lo anuncie
    setTimeout(() => node.append(...content), 0);
    if (isSuccess) {
        setTimeout(() => node.remove(), VISIBLE_MILLISECONDS);
    }
}

/** Aviso que corresponde a un error de axios. */
function failure(error) {
    const { message, kind } = describeError(error);
    show(message, kind);
}

/** Guarda el aviso de éxito para mostrarlo en la página a la que se va. */
function later(message) {
    sessionStorage.setItem(PENDING_KEY, message);
}

function showPending() {
    const stored = sessionStorage.getItem(PENDING_KEY);
    sessionStorage.removeItem(PENDING_KEY);
    const flash = document.querySelector('[data-flash]');
    if (flash) {
        show(flash.getAttribute('data-flash'), flash.getAttribute('data-kind'));
    } else if (stored) {
        show(stored);
    }
}

/** Resuelve true solo si se pulsa el botón de la acción. */
function confirmDialog({ title, message, action, isDanger = true }) {
    return new Promise((resolve) => {
        const { dialog, body, foot } = openDialog(title);
        body.append(element('p', {}, [message]));
        const cancel = element('button', { type: 'button', class: 'btn' }, ['Cancelar']);
        const accept = element('button', { type: 'button', class: isDanger ? 'btn danger' : 'btn primary' }, [action]);
        let isAccepted = false;
        cancel.addEventListener('click', () => dialog.close());
        accept.addEventListener('click', () => {
            isAccepted = true;
            dialog.close();
        });
        dialog.addEventListener('close', () => resolve(isAccepted));
        foot.append(cancel, accept);
        cancel.focus();
    });
}

module.exports = {
    show, failure, later, showPending, confirm: confirmDialog,
};
