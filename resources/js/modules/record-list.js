// Listas de los módulos: se cargan una vez, se filtran en el navegador y eliminan sin recargar.
const vueModule = require('vue');

const Vue = vueModule.default || vueModule;
const { axios } = require('./http');
const notify = require('./notify');

const normalize = (text) => String(text === null || text === undefined ? '' : text)
    .normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();

const STATE_FILTERS = {
    pendientes: (row) => !row.tiene_resultado,
    resultado: (row) => row.tiene_resultado,
    'no-aptas': (row) => row.no_apta,
};

function mountList(root) {
    const settings = Object.assign({}, root.dataset);
    const searchBox = document.getElementById('search');
    const list = new Vue({
        el: root,
        data: {
            rows: [], query: searchBox ? searchBox.value : '', state: settings.state || 'todas', status: 'loading',
        },
        computed: {
            visibleRows() {
                const fields = settings.searchFields.split(',');
                const query = normalize(this.query.trim());
                const matchesState = STATE_FILTERS[this.state] || (() => true);

                return this.rows.filter((row) => matchesState(row)
                    && normalize(fields.map((field) => row[field]).join(' ')).includes(query));
            },
        },
        methods: {
            load() {
                axios.get(settings.source)
                    .then((response) => {
                        this.rows = response.data;
                        this.status = 'ready';
                    })
                    .catch((error) => {
                        this.status = 'failed';
                        notify.failure(error);
                    });
            },
            async remove(row, label) {
                const isConfirmed = await notify.confirm({
                    title: `Eliminar ${settings.noun}`,
                    message: `Se eliminará «${label}». No se puede deshacer.`,
                    action: 'Eliminar',
                });
                if (!isConfirmed) {
                    return;
                }
                axios.delete(`${settings.deleteUrl}/${row[settings.key]}`)
                    .then(() => {
                        notify.show('Registro eliminado.');
                        this.load();
                    })
                    .catch(notify.failure);
            },
            async toggleStatus(row) {
                const isDisabled = Number(row.estado) === 1;
                const verb = isDisabled ? 'Habilitar' : 'Deshabilitar';
                const isConfirmed = await notify.confirm({
                    title: `${verb} usuario`,
                    message: `${verb} a «${row.name}».`,
                    action: verb,
                    isDanger: !isDisabled,
                });
                if (!isConfirmed) {
                    return;
                }
                axios.post(`${settings.statusUrl}/${row[settings.key]}`)
                    .then(() => {
                        notify.show('Los cambios se guardaron.');
                        this.load();
                    })
                    .catch(notify.failure);
            },
            setState(state) {
                this.state = state;
            },
            clearFilters() {
                this.state = 'todas';
                this.query = '';
                if (searchBox) {
                    searchBox.value = '';
                }
            },
        },
    });
    if (searchBox) {
        searchBox.addEventListener('input', () => {
            list.query = searchBox.value;
        });
        // En una lista, Enter no cambia de página: ya se filtró
        searchBox.form.addEventListener('submit', (event) => event.preventDefault());
    }
    document.addEventListener('records:changed', () => list.load());
    list.load();
}

function init() {
    document.querySelectorAll('[data-list]').forEach(mountList);
}

module.exports = { init };
