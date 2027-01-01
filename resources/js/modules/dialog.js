const { element, icon } = require('./dom');

/** Ventana modal con título, cuerpo y botones; se retira del documento al cerrarse. */
function openDialog(title) {
    const close = element('button', { type: 'button', class: 'btn icon', 'aria-label': 'Cerrar' }, [icon('close')]);
    const body = element('div', { class: 'body' });
    const foot = element('div', { class: 'foot' });
    const heading = element('h2', {}, [title]);
    const dialog = element('dialog', {}, [element('div', { class: 'head' }, [heading, close]), body, foot]);
    close.addEventListener('click', () => dialog.close());
    dialog.addEventListener('close', () => dialog.remove());
    document.body.append(dialog);
    dialog.showModal();

    return { dialog, body, foot };
}

module.exports = { openDialog };
