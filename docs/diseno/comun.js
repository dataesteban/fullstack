// Datos inventados, reglas y piezas de interfaz que comparten los prototipos web y móvil.
'use strict';

// Resolución 2115 de 2007. scale es solo el tope del dibujo de cada escala.
const PARAMETERS = [
  { key: 'turbiedad', name: 'Turbiedad', unit: 'UNT', min: 0, max: 2, score: 15, scale: 8 },
  { key: 'color', name: 'Color aparente', unit: 'UPC', min: 0, max: 15, score: 6, scale: 40 },
  { key: 'ph', name: 'pH', unit: '', min: 6.5, max: 9, score: 1.5, scale: 14 },
  { key: 'cloro', name: 'Cloro residual libre', unit: 'mg/L', min: 0.3, max: 2, score: 15, scale: 3 },
  { key: 'coliformes', name: 'Coliformes totales', unit: 'UFC/100 cm³', min: 0, max: 0, score: 15, scale: 20 },
  { key: 'ecoli', name: 'E. coli', unit: 'UFC/100 cm³', min: 0, max: 0, score: 25, scale: 20 },
  { key: 'conductividad', name: 'Conductividad', unit: 'µS/cm', min: 0, max: 1000, score: null, scale: 1500 },
];

const LEVELS = [
  { id: 'none', name: 'Sin riesgo', limit: 5, icon: 'check-circle-outline' },
  { id: 'low', name: 'Riesgo bajo', limit: 14, icon: 'information-outline' },
  { id: 'medium', name: 'Riesgo medio', limit: 35, icon: 'alert-outline' },
  { id: 'high', name: 'Riesgo alto', limit: 80, icon: 'alert-octagon-outline' },
  { id: 'unviable', name: 'Inviable sanitariamente', limit: 100, icon: 'cancel' },
];

const ROLES = ['Administrador', 'Admin. secundario', 'Administrativo'];
const SAMPLE_TYPES = ['Simple', 'Compuesta', 'Integrada'];
const PLACES = {
  Cundinamarca: ['Chía', 'La Calera', 'Zipaquirá'],
  Boyacá: ['Tunja', 'Paipa', 'Villa de Leyva'],
  Tolima: ['Ibagué', 'Honda', 'Melgar'],
};
const TODAY = '2026-12-31';
const NOW = '10:42';
const GPS = { latitud: '4.8616', longitud: '-74.0327', altitud: '2564' };

const esc = value => String(value ?? '').replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
const icon = name => `<i class="i i-${name}" aria-hidden="true"></i>`;
const formatNumber = value => String(value).replace('.', ',');
const formatDate = iso => iso.split('-').reverse().join('/');
const toNumber = text => {
  const normalized = String(text ?? '').trim().replace(',', '.');
  return /^\d+(\.\d+)?$/.test(normalized) ? Number(normalized) : null;
};

const isMet = (parameter, value) => value >= parameter.min && value <= parameter.max;

function limitText(parameter) {
  const unit = parameter.unit ? ` ${parameter.unit}` : '';
  if (parameter.max === 0) return `0${unit}`;
  if (parameter.min === 0) return `hasta ${formatNumber(parameter.max)}${unit}`;
  return `${formatNumber(parameter.min)} a ${formatNumber(parameter.max)}${unit}`;
}

/** IRCA = puntajes de lo que incumple / puntajes de lo analizado × 100. */
function evaluate(values) {
  let analyzed = 0;
  let failed = 0;
  for (const parameter of PARAMETERS) {
    const value = toNumber(values[parameter.key]);
    if (value === null || parameter.score === null) continue;
    analyzed += parameter.score;
    failed += isMet(parameter, value) ? 0 : parameter.score;
  }
  if (!analyzed) return { irca: null, level: null, isSuitable: false, analyzed, failed };
  const irca = Math.round((failed / analyzed) * 1000) / 10;
  const level = LEVELS.find(item => irca <= item.limit);
  return { irca, level, isSuitable: level.id === 'none', analyzed, failed };
}

const levelChip = level => level
  ? `<span class="chip ${level.id}">${icon(level.icon)}${level.name}</span>`
  : `<span class="chip pending">${icon('clock-outline')}Pendiente</span>`;

const verdict = result => result.irca === null
  ? `<p class="verdict muted">${icon('clock-outline')}Sin veredicto</p>`
  : `<p class="verdict ${result.level.id}">${icon(result.level.icon)}${result.isSuitable ? 'Apta' : 'No apta'} para consumo</p>`;

function ruler(result) {
  let start = 0;
  const bands = LEVELS.map(level => {
    const active = result.level?.id === level.id ? ' active' : '';
    const band = `<span class="${level.id}${active}" style="flex:${level.limit - start}" title="${level.name}"></span>`;
    start = level.limit;
    return band;
  }).join('');
  const marker = result.irca === null ? '' : `<i class="marker" style="left:${result.irca}%"></i>`;
  const label = result.irca === null ? 'Sin IRCA' : `IRCA ${formatNumber(result.irca)} por ciento, ${result.level.name}`;
  return `<div class="ruler" role="img" aria-label="${label}">${marker}<div class="bands">${bands}</div>
    <div class="ticks">${[0, 14, 35, 80, 100].map(n => `<b style="left:${n}%">${n}</b>`).join('')}</div></div>`;
}

function gauge(parameter, text) {
  const value = toNumber(text);
  const toPercent = n => Math.min(100, (n / parameter.scale) * 100);
  const left = toPercent(parameter.min);
  const mark = value === null ? ''
    : `<span class="value${isMet(parameter, value) ? '' : ' out'}" style="left:${toPercent(value)}%"></span>`;
  return `<div class="gauge" aria-hidden="true">
    <span class="range" style="left:${left}%;width:${toPercent(parameter.max) - left}%"></span>${mark}</div>`;
}

function compliance(parameter, text) {
  const value = toNumber(text);
  if (value === null) return '<span class="muted">No analizado</span>';
  if (isMet(parameter, value)) return `<span class="chip none">${icon('check')}Cumple</span>`;
  return `<span class="chip high">${icon('close')}No cumple</span>`;
}

const measure = (turbiedad, color, ph, cloro, coliformes, ecoli, conductividad) =>
  ({ turbiedad, color, ph, cloro, coliformes, ecoli, conductividad });

function seedData() {
  const sample = (id, documento, cliente, punto, departamento, municipio, fecha, values, type = 'Simple') => ({
    id, documento, cliente, punto, departamento, municipio, tipo: type,
    direccion: 'Vereda El Salitre, km 2', fecha, hora: '08:15', ...GPS,
    values, fechaResultado: values ? TODAY : null,
  });
  return {
    samples: [
      sample(148, '900512', 'Acueducto Veredal La Fuente', 'Tanque de almacenamiento', 'Cundinamarca', 'La Calera', '2026-12-31', null),
      sample(147, '830114', 'Conjunto Los Sauces', 'Grifo de la portería', 'Cundinamarca', 'Chía', '2026-12-30', null),
      sample(146, '52114', 'Marta Rincón', 'Aljibe de la finca', 'Boyacá', 'Paipa', '2026-12-29', null),
      sample(145, '890201', 'Colegio San Isidro', 'Bebedero del patio', 'Tolima', 'Ibagué', '2026-12-28', measure('1.1', '8', '7.4', '0.9', '0', '0', '310')),
      sample(144, '900512', 'Acueducto Veredal La Fuente', 'Bocatoma quebrada', 'Cundinamarca', 'La Calera', '2026-12-28', measure('6.8', '32', '6.1', '0', '14', '6', '190'), 'Compuesta'),
      sample(143, '800233', 'Lácteos del Valle', 'Red interna, planta', 'Boyacá', 'Tunja', '2026-12-27', measure('3.4', '12', '7.1', '0.6', '0', '0', '420')),
      sample(142, '830114', 'Conjunto Los Sauces', 'Tanque elevado', 'Cundinamarca', 'Chía', '2026-12-26', measure('1.6', '14', '7.8', '0.1', '0', '0', '515'), 'Integrada'),
      sample(141, '41980', 'Jaime Ortiz', 'Pozo profundo', 'Tolima', 'Melgar', '2026-12-22', measure('1.8', '9', '6.3', '1.2', '0', '0', '1180')),
    ],
    modules: {
      clientes: [
        { documento: '900512', nombre: 'Acueducto Veredal La Fuente', correo: 'fuente@ejemplo.co', telefono: '3105550101' },
        { documento: '830114', nombre: 'Conjunto Los Sauces', correo: 'sauces@ejemplo.co', telefono: '3105550102' },
        { documento: '52114', nombre: 'Marta Rincón', correo: 'marta@ejemplo.co', telefono: '3105550103' },
        { documento: '890201', nombre: 'Colegio San Isidro', correo: 'colegio@ejemplo.co', telefono: '3105550104' },
        { documento: '800233', nombre: 'Lácteos del Valle', correo: 'lacteos@ejemplo.co', telefono: '3105550105' },
        { documento: '41980', nombre: 'Jaime Ortiz', correo: 'jaime@ejemplo.co', telefono: '3105550106' },
        { documento: '71455', nombre: 'Panadería El Trigo', correo: 'trigo@ejemplo.co', telefono: '3105550107' },
      ],
      parametros: PARAMETERS.map(p => ({ nombre: p.name, unidad: p.unit || 'Unidades de pH', limite: limitText(p), puntaje: p.score === null ? 'Sin puntaje' : formatNumber(p.score) })),
      encargados: [
        { nombre: 'Laura Peña', cargo: 'instructor', correo: 'laura@ejemplo.co', telefono: '3205550111' },
        { nombre: 'Andrés Mora', cargo: 'aprendiz', correo: 'andres@ejemplo.co', telefono: '3205550112' },
      ],
      usuarios: [
        { nombre: 'Diana Torres', correo: 'diana@ejemplo.co', rol: ROLES[0], estado: 'Activo' },
        { nombre: 'Camilo Ruiz', correo: 'camilo@ejemplo.co', rol: ROLES[1], estado: 'Activo' },
        { nombre: 'Sofía León', correo: 'sofia@ejemplo.co', rol: ROLES[2], estado: 'Activo' },
        { nombre: 'Pedro Gil', correo: 'pedro@ejemplo.co', rol: ROLES[2], estado: 'Deshabilitado' },
      ],
    },
  };
}

const MODULES = {
  clientes: { title: 'Clientes', one: 'cliente', icon: 'account-group-outline', fields: [['documento', 'Documento'], ['nombre', 'Nombre'], ['correo', 'Correo'], ['telefono', 'Teléfono']] },
  parametros: { title: 'Parámetros', one: 'parámetro', icon: 'tune-variant', fields: [['nombre', 'Parámetro'], ['unidad', 'Unidad'], ['limite', 'Valor aceptable'], ['puntaje', 'Puntaje IRCA']] },
  encargados: { title: 'Encargados', one: 'encargado', icon: 'badge-account-outline', fields: [['nombre', 'Nombre'], ['cargo', 'Cargo'], ['correo', 'Correo'], ['telefono', 'Teléfono']] },
  usuarios: { title: 'Usuarios', one: 'usuario', icon: 'account-key-outline', fields: [['nombre', 'Nombre'], ['correo', 'Correo'], ['rol', 'Rol'], ['estado', 'Estado']] },
};

const params = new URLSearchParams(location.search);
const state = {
  ...seedData(),
  role: Number(params.get('rol') ?? 0),
  theme: params.get('tema') === 'oscuro' ? 'dark' : 'light',
  server: '192.168.1.20',
};
document.documentElement.dataset.theme = state.theme;

const isAdmin = () => state.role < 2;
const findSample = id => state.samples.find(s => s.id === Number(id));
const sampleResult = s => evaluate(s.values ?? {});

const FILTERS = {
  todas: { name: 'Todas', match: () => true },
  pendientes: { name: 'Pendientes', match: s => !s.values },
  resultado: { name: 'Con resultado', match: s => Boolean(s.values) },
  'no-aptas': { name: 'No aptas', match: s => Boolean(s.values) && !sampleResult(s).isSuitable },
};

function searchSamples(filter, text) {
  const query = text.trim().toLowerCase();
  return state.samples.filter(FILTERS[filter].match).filter(s =>
    [s.id, s.documento, s.cliente, s.punto, s.municipio].join(' ').toLowerCase().includes(query));
}

/** Razón por la que no se puede borrar un registro de un módulo; vacío si se puede. */
function deletionBlock(module, row) {
  if (module === 'clientes' && state.samples.some(s => s.documento === row.documento)) {
    return 'Este cliente tiene muestras registradas y no se puede eliminar.';
  }
  if (module === 'parametros' && row.puntaje !== 'Sin puntaje') {
    return 'Es un parámetro de la Resolución 2115: se edita, pero no se elimina.';
  }
  return '';
}

const canManage = (module, row) => !(module === 'usuarios' && state.role === 1 && row.rol === ROLES[0]);

function toast(message, iconName = 'check-circle-outline') {
  document.querySelector('.toast')?.remove();
  const node = document.createElement('div');
  node.className = 'toast';
  node.setAttribute('role', 'status');
  node.innerHTML = `${icon(iconName)}<span>${esc(message)}</span>`;
  (document.querySelector('dialog[open]') ?? document.body).append(node);
  setTimeout(() => node.remove(), 3500);
}

/** Diálogo único para confirmar, ver y editar. onConfirm devuelve false para dejarlo abierto. */
function openDialog({ title, body, confirm, danger, onConfirm }) {
  const dialog = document.createElement('dialog');
  dialog.innerHTML = `<form method="dialog"><div class="head"><h2>${esc(title)}</h2>
    <button class="btn icon" value="cancel" formnovalidate aria-label="Cerrar">${icon('close')}</button></div>
    <div class="body">${body}</div>
    <div class="foot"><button class="btn" value="cancel" formnovalidate>${confirm ? 'Cancelar' : 'Cerrar'}</button>
    ${confirm ? `<button class="btn ${danger ? 'danger' : 'primary'}" value="ok">${esc(confirm)}</button>` : ''}</div></form>`;
  dialog.querySelector('form').addEventListener('submit', event => {
    const isOk = event.submitter?.value === 'ok';
    if (isOk && onConfirm?.(new FormData(event.target)) === false) event.preventDefault();
  });
  dialog.addEventListener('close', () => dialog.remove());
  document.body.append(dialog);
  dialog.showModal();
}

function toggleTheme() {
  state.theme = state.theme === 'dark' ? 'light' : 'dark';
  document.documentElement.dataset.theme = state.theme;
}

const themeButton = () => `<button class="btn icon" data-action="theme"
  aria-label="Cambiar a tema ${state.theme === 'dark' ? 'claro' : 'oscuro'}" title="Cambiar tema">
  ${icon(state.theme === 'dark' ? 'white-balance-sunny' : 'weather-night')}</button>`;

/** Formulario de un registro de módulo (crear o editar). */
function editRecord(module, index, render) {
  const config = MODULES[module];
  const rows = state.modules[module];
  const row = rows[index] ?? {};
  openDialog({
    title: `${index === undefined ? 'Crear' : 'Editar'} ${config.one}`,
    body: config.fields.map(([key, label]) => `<div class="field"><label for="f-${key}">${label}</label>
      <input id="f-${key}" name="${key}" value="${esc(row[key])}" required></div>`).join(''),
    confirm: 'Guardar',
    onConfirm: data => {
      const record = Object.fromEntries(data);
      if (index === undefined) rows.push(record); else rows[index] = record;
      render();
      toast('Cambios guardados');
    },
  });
}

function deleteRecord(module, index, render) {
  const row = state.modules[module][index];
  const reason = deletionBlock(module, row);
  if (reason) {
    openDialog({ title: 'No se puede eliminar', body: `<p>${reason}</p>` });
    return;
  }
  openDialog({
    title: `Eliminar ${MODULES[module].one}`,
    body: `<p>Se eliminará «${esc(row.nombre)}». No se puede deshacer.</p>`,
    confirm: 'Eliminar', danger: true,
    onConfirm: () => { state.modules[module].splice(index, 1); render(); toast('Registro eliminado'); },
  });
}

function confirmDeleteSample(sample, onDeleted) {
  if (sample.values) {
    openDialog({ title: 'No se puede eliminar', body: `<p>La muestra #${sample.id} tiene un resultado registrado. Elimine primero el resultado.</p>` });
    return;
  }
  openDialog({
    title: `Eliminar la muestra #${sample.id}`, body: '<p>No se puede deshacer.</p>', confirm: 'Eliminar', danger: true,
    onConfirm: () => { state.samples.splice(state.samples.indexOf(sample), 1); onDeleted(); toast('Muestra eliminada'); },
  });
}

function confirmDeleteResult(sample, onDeleted) {
  openDialog({
    title: `Eliminar el resultado de la muestra #${sample.id}`, body: '<p>La muestra vuelve a quedar pendiente.</p>',
    confirm: 'Eliminar', danger: true,
    onConfirm: () => { sample.values = null; onDeleted(); toast('Resultado eliminado'); },
  });
}

/** Actualiza la regla, el veredicto y cada fila mientras se escriben los valores de un resultado. */
function bindResultForm(form) {
  const update = () => {
    const values = Object.fromEntries(new FormData(form));
    const result = evaluate(values);
    for (const parameter of PARAMETERS) {
      const text = values[parameter.key].trim();
      const invalid = text !== '' && toNumber(text) === null;
      form.elements[parameter.key].setAttribute('aria-invalid', invalid);
      form.querySelector(`[data-gauge="${parameter.key}"]`).innerHTML = gauge(parameter, text);
      form.querySelector(`[data-check="${parameter.key}"]`).innerHTML =
        invalid ? `<span class="chip high">${icon('alert-outline')}Escriba un número</span>` : compliance(parameter, text);
    }
    document.querySelectorAll('[data-live]').forEach(node => { node.innerHTML = liveIrca(result, node.dataset.live); });
  };
  form.addEventListener('input', update);
  update();
}

function liveIrca(result, variant) {
  const number = result.irca === null ? '—' : formatNumber(result.irca);
  const reading = `<p class="reading"><strong>${number}</strong><span>% IRCA</span></p>`;
  if (variant === 'compact') return `<div class="compact">${reading}<div>${result.level ? levelChip(result.level) : '<p class="hint">Escriba al menos un valor con puntaje.</p>'}${verdict(result)}</div></div>`;
  return `${reading}<p>${result.level ? levelChip(result.level) : 'Escriba al menos un valor con puntaje.'}</p>
    ${verdict(result)}${ruler(result)}
    <p class="hint">Puntos que incumplen: ${formatNumber(result.failed)} de ${formatNumber(result.analyzed)} analizados.</p>`;
}

/** Guarda el resultado si hay valores válidos y al menos uno puntúa. */
function saveResult(sample, form) {
  const values = Object.fromEntries(new FormData(form));
  const hasInvalid = PARAMETERS.some(p => values[p.key].trim() !== '' && toNumber(values[p.key]) === null);
  if (hasInvalid || evaluate(values).irca === null) {
    toast('Corrija los valores marcados y registre al menos un parámetro con puntaje.', 'alert-outline');
    return false;
  }
  sample.values = values;
  sample.fechaResultado = TODAY;
  return true;
}
