@extends('layouts.app')

@section('usesVue', 'si')

@section('contentApp')
@php
    $isAdmin = in_array((int) auth()->user()->Tipo_usuario, [0, 1], true);
    $filters = ['todas' => 'Todas', 'pendientes' => 'Pendientes', 'resultado' => 'Con resultado', 'no-aptas' => 'No aptas'];
    $state = is_string(request('estado')) && isset($filters[request('estado')]) ? request('estado') : 'todas';
@endphp
<div class="page" data-list data-source="{{ url('/buscarMuestra/-') }}" data-delete-url="{{ url('/tomaMuestras') }}" data-key="id_muestra"
     data-noun="muestra" data-state="{{ $state }}" data-search-fields="id_muestra,documento,NombreCompleto,punto_muestreo,CiuNombre" v-cloak>
    <div class="page-head">
        <h1>Muestras</h1>
        @if ($isAdmin)
            <a class="btn primary" href="{{ url('/tomaMuestraAgregar') }}"><i class="i i-plus" aria-hidden="true"></i>Registrar muestra</a>
        @endif
    </div>
    <div class="toolbar">
        <div class="seg" role="group" aria-label="Filtrar por estado">
            @foreach ($filters as $key => $label)
                <button type="button" :aria-pressed="String(state === '{{ $key }}')" @click="setState('{{ $key }}')">{{ $label }}</button>
            @endforeach
        </div>
    </div>
    <section class="panel">
        <table class="stack" v-if="visibleRows.length">
            <thead><tr><th>Muestra</th><th>Cliente</th><th>Punto</th><th>Municipio</th><th>Muestreo</th><th>Nivel</th><th><span class="sr-only">Acciones</span></th></tr></thead>
            <tbody>
                <tr v-for="row in visibleRows" :key="row.id_muestra">
                    <td data-label="Muestra"><a :href="'{{ url('/vistaTomaMuestras') }}/' + row.id_muestra">#@{{ row.id_muestra }}</a></td>
                    <td data-label="Cliente"><span>@{{ row.NombreCompleto || 'Sin cliente' }}<br><small class="muted">@{{ row.documento }}</small></span></td>
                    <td data-label="Punto">@{{ row.punto_muestreo }}</td>
                    <td data-label="Municipio">@{{ row.CiuNombre }}</td>
                    <td data-label="Muestreo">@{{ row.fecha_muestreo.split('-').reverse().join('/') }}</td>
                    <td data-label="Nivel"><span class="chip" :class="row.nivel.key"><i class="i" :class="'i-' + row.nivel.icon" aria-hidden="true"></i>@{{ row.nivel.label }}</span></td>
                    <td class="actions">
                        <a class="btn" v-if="row.tiene_resultado" :href="'{{ url('/resultadoVerMas') }}/' + row.id_muestra"><i class="i i-eye-outline" aria-hidden="true"></i>Ver resultado</a>
                        <a class="btn" v-else :href="'{{ url('/registro_resultado_muestra') }}/' + row.id_muestra"><i class="i i-clipboard-check-outline" aria-hidden="true"></i>Registrar resultado</a>
                        <a class="btn icon" :href="'{{ url('/tomaMuestras') }}/' + row.id_muestra" title="Editar" :aria-label="'Editar muestra ' + row.id_muestra"><i class="i i-pencil-outline" aria-hidden="true"></i></a>
                        @if ($isAdmin)
                            <button type="button" class="btn icon danger" @click="remove(row, 'la muestra #' + row.id_muestra)" title="Eliminar" :aria-label="'Eliminar muestra ' + row.id_muestra"><i class="i i-trash-can-outline" aria-hidden="true"></i></button>
                        @endif
                    </td>
                </tr>
            </tbody>
        </table>
        <div class="empty" v-else>
            <p v-if="status === 'loading'">Cargando…</p>
            <p v-else-if="status === 'failed'">No se pudo cargar la lista. Recargue la página.</p>
            <template v-else>
                <i class="i i-test-tube" aria-hidden="true"></i>
                <p>No hay muestras que coincidan.</p>
                <button type="button" class="btn" @click="clearFilters"><i class="i i-filter-remove-outline" aria-hidden="true"></i>Quitar filtros</button>
            </template>
        </div>
    </section>
</div>
@endsection
