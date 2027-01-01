// Descargas con aviso veraz: el éxito sale solo si llegó el archivo esperado.
// Sin JavaScript el enlace descarga como cualquiera.
const { axios } = require('./http');
const notify = require('./notify');

const FALLBACK_NAME = 'descarga';
const RELEASE_MILLISECONDS = 1000;

/** El JSON de un error también llega como Blob: se lee para poder dar el motivo. */
async function readBlobError(error) {
    const { response } = error;
    if (response && response.data instanceof Blob) {
        try {
            response.data = JSON.parse(await response.data.text());
        } catch (parseFailure) {
            response.data = {};
        }
    }

    return error;
}

function readFileName(disposition) {
    const found = /filename="?([^";]+)"?/.exec(disposition || '');

    return found ? found[1] : FALLBACK_NAME;
}

function save(blob, name) {
    const address = URL.createObjectURL(blob);
    const anchor = document.createElement('a');
    anchor.href = address;
    anchor.download = name;
    document.body.append(anchor);
    anchor.click();
    anchor.remove();
    setTimeout(() => URL.revokeObjectURL(address), RELEASE_MILLISECONDS);
}

async function download(link) {
    try {
        const response = await axios.get(link.href, { responseType: 'blob' });
        if (!String(response.headers['content-type']).startsWith(link.dataset.type)) {
            notify.failure({ response: { status: 500 } });
            return;
        }
        save(response.data, readFileName(response.headers['content-disposition']));
        notify.show(link.dataset.download);
    } catch (error) {
        notify.failure(await readBlobError(error));
    }
}

function init() {
    const pending = new Set();
    document.addEventListener('click', (event) => {
        const link = event.target.closest('a[data-download]');
        if (!link || event.ctrlKey || event.metaKey || event.shiftKey) {
            return;
        }
        event.preventDefault();
        if (!pending.has(link)) {
            pending.add(link);
            download(link).finally(() => pending.delete(link));
        }
    });
}

module.exports = { init };
