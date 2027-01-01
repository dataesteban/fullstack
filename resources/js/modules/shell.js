// Tema y menú lateral. Ninguno de los dos vuelve a pintar la página, así que el foco no se mueve.
const { axios } = require('./http');

const THEME_KEY = 'h2o-theme';
const PING_MILLISECONDS = 30000;
const PING_TIMEOUT_MILLISECONDS = 5000;

function describeTheme(button) {
    const isDark = document.documentElement.dataset.theme === 'dark';
    button.setAttribute('aria-label', `Cambiar a tema ${isDark ? 'claro' : 'oscuro'}`);
    button.querySelector('.i').className = `i i-${isDark ? 'white-balance-sunny' : 'weather-night'}`;
}

function initTheme() {
    document.querySelectorAll('[data-theme-toggle]').forEach((button) => {
        describeTheme(button);
        button.addEventListener('click', () => {
            const theme = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
            document.documentElement.dataset.theme = theme;
            localStorage.setItem(THEME_KEY, theme);
            describeTheme(button);
        });
    });
}

function initMenu() {
    const button = document.querySelector('[data-menu-toggle]');
    const menu = document.querySelector('.side');
    if (!button || !menu) {
        return;
    }
    const setOpen = (isOpen) => {
        menu.classList.toggle('open', isOpen);
        button.setAttribute('aria-expanded', String(isOpen));
    };
    button.addEventListener('click', () => {
        const isOpen = !menu.classList.contains('open');
        setOpen(isOpen);
        if (isOpen) {
            menu.querySelector('a').focus();
        }
    });
    document.addEventListener('keydown', (event) => {
        if (event.key === 'Escape' && menu.classList.contains('open')) {
            setOpen(false);
            button.focus();
        }
    });
    document.addEventListener('click', (event) => {
        if (!menu.contains(event.target) && !button.contains(event.target)) {
            setOpen(false);
        }
    });
}

/** El pie refleja la última respuesta del servidor y lo consulta cada tanto con la pestaña visible. */
function initConnection() {
    const indicator = document.querySelector('[data-connection]');
    if (!indicator) {
        return;
    }
    const setConnected = (isConnected) => {
        indicator.classList.toggle('off', !isConnected);
        indicator.querySelector('b').textContent = isConnected ? 'Conectado' : 'Sin conexión';
    };
    axios.interceptors.response.use(
        (response) => {
            setConnected(true);

            return response;
        },
        (error) => {
            setConnected(Boolean(error.response));

            return Promise.reject(error);
        },
    );
    const ping = () => {
        if (document.visibilityState === 'visible') {
            // El resultado lo recoge el interceptor
            axios.get(indicator.dataset.ping, { timeout: PING_TIMEOUT_MILLISECONDS }).catch(() => {});
        }
    };
    setInterval(ping, PING_MILLISECONDS);
    document.addEventListener('visibilitychange', ping);
    window.addEventListener('online', ping);
    window.addEventListener('offline', () => setConnected(false));
    setConnected(navigator.onLine);
}

function init() {
    initTheme();
    initMenu();
    initConnection();
}

module.exports = { init };
