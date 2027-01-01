/** Crea un elemento; los textos van como texto, nunca como HTML. */
function element(tag, attributes = {}, children = []) {
    const node = document.createElement(tag);
    Object.keys(attributes).forEach((name) => node.setAttribute(name, attributes[name]));
    children.forEach((child) => node.append(child));

    return node;
}

function icon(name) {
    return element('i', { class: `i i-${name}`, 'aria-hidden': 'true' });
}

/** Campo por su nombre. form.elements[nombre] con un nombre numérico buscaría por posición. */
function findField(form, name) {
    return form.querySelector(`[name="${CSS.escape(String(name))}"]`);
}

module.exports = { element, icon, findField };
