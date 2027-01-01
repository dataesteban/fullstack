// IRCA mientras se digita: el cálculo y el dibujo los devuelve el servidor.
const { axios } = require('./http');
const { describeError } = require('./notice-rules');
const notify = require('./notify');
const { findField } = require('./dom');

const DELAY_MILLISECONDS = 250;

function paint(form, data) {
    form.querySelector('[data-live]').innerHTML = data.resumen;
    Object.keys(data.filas).forEach((id) => {
        const row = data.filas[id];
        form.querySelector(`[data-gauge="${id}"]`).innerHTML = row.escala;
        form.querySelector(`[data-check="${id}"]`).innerHTML = row.cumple;
        findField(form, id).setAttribute('aria-invalid', String(row.estado === 'invalid'));
    });
}

function init() {
    const form = document.querySelector('form[data-preview-url]');
    if (!form) {
        return;
    }
    let timer = null;
    let latest = 0;
    const update = () => {
        latest += 1;
        const request = latest;
        axios.post(form.dataset.previewUrl, new URLSearchParams(new FormData(form)))
            .then((response) => {
                // Solo pinta la respuesta de lo último que se escribió
                if (request === latest) {
                    paint(form, response.data);
                }
            })
            .catch((error) => {
                if (request === latest) {
                    const box = document.createElement('p');
                    box.className = 'alert warning';
                    box.textContent = describeError(error).message;
                    form.querySelector('[data-live]').replaceChildren(box);
                    notify.failure(error);
                }
            });
    };
    form.addEventListener('input', () => {
        clearTimeout(timer);
        timer = setTimeout(update, DELAY_MILLISECONDS);
    });
    // La barra fija del IRCA no debe tapar el campo enfocado
    const aside = form.querySelector('aside');
    form.addEventListener('focusin', (event) => {
        const isSticky = getComputedStyle(aside).position === 'sticky' && window.innerWidth <= 720;
        const margin = isSticky ? aside.offsetHeight + 48 : 48;
        document.documentElement.style.scrollPaddingBottom = `${margin}px`;
        if (event.target.matches('input') && event.target.getBoundingClientRect().bottom > window.innerHeight - margin) {
            event.target.scrollIntoView({ block: 'center' });
        }
    });
}

module.exports = { init };
