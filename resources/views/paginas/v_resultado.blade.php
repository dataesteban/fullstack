@extends('layouts.app')

@section('usesVue', 'si')

@section('contentApp')
<div class="page" data-list data-source="{{ url('/resultadoBuscar/-') }}" data-delete-url="{{ url('/resultado') }}" data-key="id_resultado"
     data-noun="resultado" data-search-fields="id_muestra,documento,NombreCompleto,punto_muestreo" v-cloak>
    <div class="page-head">
        <h1>Resultados</h1>
        <a class="btn" href="{{ route('resultado.excel') }}" data-download="El archivo de Excel se descargó." data-type="{{ \App\Exports\XlsxWriter::MIME_TYPE }}"><i class="i i-download" aria-hidden="true"></i>Exportar a Excel</a>
    </div>
    <section class="panel">
        <table class="stack" v-if="visibleRows.length">
            <thead><tr><th>Muestra</th><th>Cliente</th><th>Punto</th><th>Analizada</th><th class="number">IRCA</th><th>Nivel</th><th><span class="sr-only">Acciones</span></th></tr></thead>
            <tbody>
                <tr v-for="row in visibleRows" :key="row.id_resultado">
                    <td data-label="Muestra">#@{{ row.id_muestra }}</td>
                    <td data-label="Cliente"><span>@{{ row.NombreCompleto || 'Sin cliente' }}<br><small class="muted">@{{ row.documento }}</small></span></td>
                    <td data-label="Punto">@{{ row.punto_muestreo }}</td>
                    <td data-label="Analizada">@{{ (row.fecha_resultado || '').split('-').reverse().join('/') }}</td>
                    <td data-label="IRCA" class="number">@{{ row.irca === null ? '—' : String(Number(row.irca)).replace('.', ',') + ' %' }}</td>
                    <td data-label="Nivel"><span class="chip" :class="row.nivel.key"><i class="i" :class="'i-' + row.nivel.icon" aria-hidden="true"></i>@{{ row.nivel.label }}</span></td>
                    <td class="actions">
                        <a class="btn" :href="'{{ url('/resultadoVerMas') }}/' + row.id_muestra"><i class="i i-eye-outline" aria-hidden="true"></i>Ver resultado</a>
                        <a class="btn icon" :href="'{{ url('/resultado') }}/' + row.id_resultado" title="Editar" :aria-label="'Editar resultado de la muestra ' + row.id_muestra"><i class="i i-pencil-outline" aria-hidden="true"></i></a>
                        <button type="button" class="btn icon danger" @click="remove(row, 'el resultado de la muestra #' + row.id_muestra)" title="Eliminar" :aria-label="'Eliminar resultado de la muestra ' + row.id_muestra"><i class="i i-trash-can-outline" aria-hidden="true"></i></button>
                    </td>
                </tr>
            </tbody>
        </table>
        <div class="empty" v-else>
            <p v-if="status === 'loading'">Cargando…</p>
            <p v-else-if="status === 'failed'">No se pudo cargar la lista. Recargue la página.</p>
            <p v-else>No hay resultados que coincidan.</p>
        </div>
    </section>
</div>
@endsection
