// Formularios que guardan por detrás: sin red o con errores, lo escrito se queda en la pantalla.
// Sin JavaScript se envían como cualquier formulario.
const { axios } = require('./http');
const { clearErrors, reportFailure } = require('./form-errors');
const notify = require('./notify');

/** El servidor exige el nombre de un cliente nuevo aunque la consulta por documento no haya respondido. */
function openNewClientName(form, errors) {
    const name = form.elements.NombreCompleto;
    if (name && errors.NombreCompleto) {
        name.disabled = false;
        form.querySelector('#new-client-notice').hidden = false;
    }
}

function initForm(form) {
    const button = form.querySelector('[type="submit"]');
    form.addEventListener('submit', (event) => {
        event.preventDefault();
        if (button.disabled) {
            return;
        }
        button.disabled = true;
        clearErrors(form);
        document.querySelectorAll('[data-error-summary]').forEach((node) => node.remove());
        axios.post(form.getAttribute('action'), new FormData(form))
            .then((response) => {
                const data = response.data || {};
                if (data.message) {
                    notify.later(data.message);
                }
                // Reemplaza el formulario en el historial: con Atrás no se vuelve a guardar lo mismo
                window.location.replace(data.redirect || form.dataset.after);
            })
            .catch((error) => {
                button.disabled = false;
                openNewClientName(form, (error.response && error.response.data.errors) || {});
                reportFailure(form, error);
            });
    });
    // Al volver con el botón Atrás el navegador restaura la página con el botón deshabilitado
    window.addEventListener('pageshow', () => {
        button.disabled = false;
    });
}

function init() {
    document.querySelectorAll('form[data-async]').forEach(initForm);
}

module.exports = { init };
