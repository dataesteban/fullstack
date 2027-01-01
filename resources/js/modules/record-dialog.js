// Crear y editar en una ventana. El formulario es el mismo de la página propia del registro,
// que sigue funcionando sin este módulo.
const { axios } = require('./http');
const { openDialog } = require('./dialog');
const { element } = require('./dom');
const { clearErrors, reportFailure } = require('./form-errors');
const notify = require('./notify');

function submitInDialog(form, dialog) {
    form.addEventListener('submit', (event) => {
        event.preventDefault();
        const button = form.querySelector('[type="submit"]');
        button.disabled = true;
        clearErrors(form);
        axios.post(form.getAttribute('action'), new FormData(form))
            .then((response) => {
                dialog.close();
                notify.show(response.data.message);
                document.dispatchEvent(new CustomEvent('records:changed'));
            })
            .catch((error) => {
                button.disabled = false;
                reportFailure(form, error);
            });
    });
}

async function openRecordForm(url) {
    const response = await axios.get(url, { headers: { Accept: 'text/html' } });
    const page = new DOMParser().parseFromString(response.data, 'text/html');
    const form = page.querySelector('[data-record-form]');
    if (!form) {
        throw new Error('Sin formulario');
    }
    const { dialog, body, foot } = openDialog(form.getAttribute('data-title'));
    const node = document.importNode(form, true);
    const cancel = element('button', { type: 'button', class: 'btn' }, ['Cancelar']);
    cancel.addEventListener('click', () => dialog.close());
    node.querySelector('[data-cancel]').replaceWith(cancel);
    foot.remove();
    body.append(node);
    submitInDialog(node, dialog);
    const first = node.querySelector('input:not([type="hidden"]), select');
    if (first) {
        first.focus();
    }
}

function init() {
    let isOpening = false;
    document.addEventListener('click', (event) => {
        const link = event.target.closest('a[data-dialog-form]');
        if (!link || event.ctrlKey || event.metaKey || event.shiftKey) {
            return;
        }
        event.preventDefault();
        // Un doble clic no abre dos ventanas
        if (isOpening || document.querySelector('dialog[open]')) {
            return;
        }
        isOpening = true;
        openRecordForm(link.href).catch((error) => {
            // Sin respuesta o sin sesión se avisa aquí; si no, la página propia explica qué pasó
            if (error.request && (!error.response || error.response.status === 401)) {
                notify.failure(error);
                return;
            }
            window.location.assign(link.href);
        }).finally(() => {
            isOpening = false;
        });
    });
}

module.exports = { init };
