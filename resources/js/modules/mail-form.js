// Ventana y formulario de envío del informe por correo.
const { axios } = require('./http');
const { element, icon } = require('./dom');
const { showErrors, clearErrors, reportFailure } = require('./form-errors');
const { checkAttachment, findForeignResultId, formatSize } = require('./mail-attachment');
const notify = require('./notify');

function describeFile(form) {
    const info = form.querySelector('[data-file-info]');
    const file = form.elements.archivo.files[0];
    clearErrors(form);
    info.hidden = !file;
    if (!file) {
        return;
    }
    info.replaceChildren(icon('paperclip'), element('span', {}, [file.name]), element('small', {}, [formatSize(file.size)]));
    const problem = checkAttachment(file, Number(form.dataset.maximumBytes));
    if (problem) {
        showErrors(form, { archivo: [problem] });
    }
}

/** Si el informe parece de otro resultado se pregunta, sin impedir el envío. */
async function confirmAttachment(form) {
    const file = form.elements.archivo.files[0];
    const foreignId = file && findForeignResultId(file.name, form.elements.id_resultado.value);
    if (!foreignId) {
        return true;
    }

    return notify.confirm({
        title: 'Revise el adjunto',
        message: `El archivo «${file.name}» es el informe del resultado ${foreignId} y está enviando el resultado `
            + `${form.elements.id_resultado.value}. ¿Enviarlo de todas formas?`,
        action: 'Enviar de todas formas',
        isDanger: false,
    });
}

function setSending(form, isSending) {
    form.querySelector('[type="submit"]').disabled = isSending;
    form.querySelector('[data-sending]').hidden = !isSending;
}

function finish(form, message) {
    const dialog = form.closest('dialog');
    if (dialog) {
        dialog.close();
        form.reset();
        describeFile(form);
        notify.show(message);
        return;
    }
    notify.later(message);
    window.location.replace(form.dataset.after);
}

async function send(form) {
    const file = form.elements.archivo.files[0];
    const problem = file ? checkAttachment(file, Number(form.dataset.maximumBytes)) : '';
    if (problem) {
        showErrors(form, { archivo: [problem] });
        notify.show('Revise los campos marcados.', 'validation');
        return;
    }
    if (!await confirmAttachment(form)) {
        return;
    }
    clearErrors(form);
    setSending(form, true);
    axios.post(form.getAttribute('action'), new FormData(form))
        .then((response) => {
            setSending(form, false);
            finish(form, response.data.message);
        })
        .catch((error) => {
            setSending(form, false);
            reportFailure(form, error);
        });
}

function initForm(form) {
    form.elements.archivo.addEventListener('change', () => describeFile(form));
    form.addEventListener('submit', (event) => {
        event.preventDefault();
        send(form);
    });
}

function openFrom(button) {
    const dialog = document.getElementById('mail-dialog');
    const form = dialog.querySelector('form');
    form.elements.id_resultado.value = button.dataset.mailOpen;
    clearErrors(form);
    dialog.showModal();
}

function init() {
    document.querySelectorAll('form[data-mail-form]').forEach(initForm);
    document.addEventListener('click', (event) => {
        const opener = event.target.closest('[data-mail-open]');
        if (opener) {
            openFrom(opener);
        }
        if (event.target.closest('[data-mail-close]')) {
            event.preventDefault();
            document.getElementById('mail-dialog').close();
        }
    });
}

module.exports = { init };
