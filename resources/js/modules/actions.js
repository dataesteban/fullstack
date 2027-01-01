// Botones de eliminar fuera de una lista (detalle de un resultado).
const { axios } = require('./http');
const notify = require('./notify');

async function deleteFromButton(button) {
    const { dataset } = button;
    const isConfirmed = await notify.confirm({
        title: dataset.confirmTitle, message: dataset.confirmMessage, action: 'Eliminar',
    });
    if (!isConfirmed) {
        return;
    }
    axios.delete(dataset.deleteUrl)
        .then(() => {
            notify.later(dataset.done);
            window.location.replace(dataset.after);
        })
        .catch(notify.failure);
}

function init() {
    document.addEventListener('click', (event) => {
        const button = event.target.closest('button[data-delete-url]');
        if (button) {
            deleteFromButton(button);
        }
    });
}

module.exports = { init };
