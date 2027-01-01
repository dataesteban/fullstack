const { element, icon, findField } = require('./dom');
const { describeError } = require('./notice-rules');
const notify = require('./notify');

function clearErrors(form) {
    form.querySelectorAll('[data-error-for]').forEach((node) => node.remove());
    form.querySelectorAll('[aria-invalid]').forEach((node) => node.removeAttribute('aria-invalid'));
}

/**
 * Pinta el primer mensaje de cada campo debajo de él; lo escrito no se toca.
 * Devuelve los mensajes que no tuvieron dónde mostrarse: dato sin campo y formulario sin zona general.
 */
function showErrors(form, errors) {
    clearErrors(form);
    const general = form.querySelector('[data-form-body]');
    const unplaced = [];
    let firstInvalid = null;
    Object.keys(errors).forEach((name) => {
        const input = findField(form, name);
        const field = input && input.closest('.field');
        const message = element('p', { class: 'error', role: 'alert', 'data-error-for': name }, [
            icon('alert-outline'), element('span', {}, [errors[name][0]]),
        ]);
        if (field) {
            input.setAttribute('aria-invalid', 'true');
            field.append(message);
            firstInvalid = firstInvalid || input;
        } else if (general) {
            general.prepend(message);
        } else {
            unplaced.push(errors[name][0]);
        }
    });
    if (firstInvalid) {
        firstInvalid.focus();
    }

    return unplaced;
}

/** Rechazo del servidor: errores junto a sus campos y siempre un aviso, con el motivo si no cupo en otra parte. */
function reportFailure(form, error) {
    const data = (error.response && error.response.data) || {};
    let unplaced = [];
    if (data.errors) {
        unplaced = showErrors(form, data.errors);
    } else if (data.error && form.querySelector('[data-form-body]')) {
        showErrors(form, { general: [data.error] });
    }
    const { kind, message } = describeError(error);
    notify.show(unplaced.length ? unplaced.join(' ') : message, kind);
}

module.exports = { showErrors, clearErrors, reportFailure };
