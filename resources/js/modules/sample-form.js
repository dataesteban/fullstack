// Cliente por documento y municipios por departamento en el formulario de muestra.
const { axios } = require('./http');
const notify = require('./notify');

function showClient(form, name, isNew) {
    const input = form.elements.NombreCompleto;
    input.disabled = !isNew;
    if (name !== null) {
        input.value = name;
    }
    form.querySelector('#new-client-notice').hidden = !isNew;
}

function lookUpClient(form) {
    const documentNumber = form.elements.documento.value;
    showClient(form, '', false);
    if (documentNumber === '') {
        return;
    }
    axios.get(`${form.dataset.lookupUrl}/${encodeURIComponent(documentNumber)}`)
        .then((response) => {
            // Una respuesta atrasada no debe pisar el documento que se está escribiendo ahora
            if (form.elements.documento.value === documentNumber) {
                showClient(form, response.data.NombreCompleto, !response.data.NombreCompleto);
            }
        })
        // Sin respuesta se deja escribir el nombre; el servidor decide
        .catch((error) => {
            showClient(form, null, true);
            notify.failure(error);
        });
}

function listMunicipalities(form, municipalities) {
    const target = form.elements.id_municipio;
    target.length = 1;
    municipalities
        .filter((item) => String(item.id_departamento) === form.elements.id_departamento.value)
        .forEach((item) => target.add(new Option(item.CiuNombre, item.id_municipio)));
}

function init() {
    const form = document.querySelector('form[data-sample-form]');
    if (!form) {
        return;
    }
    const municipalities = JSON.parse(document.getElementById('municipalities').textContent);
    form.addEventListener('change', (event) => {
        if (event.target.name === 'documento') {
            lookUpClient(form);
        }
        if (event.target.name === 'id_departamento') {
            listMunicipalities(form, municipalities);
        }
    });
}

module.exports = { init };
