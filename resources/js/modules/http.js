const axios = require('axios');
const { findRejectionStatus } = require('./response-rules');

axios.defaults.headers.common['X-Requested-With'] = 'XMLHttpRequest';
axios.defaults.headers.common.Accept = 'application/json';

// El token sale de la galleta XSRF-TOKEN en cada envío (cabecera que pone axios): si se ingresó de nuevo
// en otra pestaña, el campo _token del formulario quedó viejo y tendría prioridad.
axios.interceptors.request.use((config) => {
    if (config.data instanceof FormData || config.data instanceof URLSearchParams) {
        config.data.delete('_token');
    }

    return config;
});

axios.interceptors.response.use((response) => {
    const status = findRejectionStatus({
        requestedUrl: new URL(response.config.url, window.location.href).href,
        finalUrl: response.request.responseURL,
        accept: response.config.headers.Accept,
        responseType: response.config.responseType,
        status: response.status,
        contentType: response.headers['content-type'],
    });
    if (status === 0) {
        return response;
    }
    const error = new Error('Respuesta no esperada');
    error.request = response.request;
    error.response = { status, data: {} };

    return Promise.reject(error);
});

module.exports = { axios };
