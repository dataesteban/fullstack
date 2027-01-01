{{--
    Lista de un módulo, pintada por Vue. Aquí no se escribe ningún dato guardado.
    title, one, source, deleteUrl, createUrl, key, nameField, searchFields, columns (etiqueta => campo).
--}}
<div class="page" data-list data-source="{{ url($source) }}" data-delete-url="{{ url($deleteUrl) }}" data-key="{{ $key }}"
     data-noun="{{ $one }}" data-search-fields="{{ implode(',', $columns) }}" @isset($statusUrl) data-status-url="{{ url($statusUrl) }}" @endisset v-cloak>
    <div class="page-head">
        <h1>{{ $title }}</h1>
        <a class="btn primary" href="{{ url($createUrl) }}" data-dialog-form><i class="i i-plus" aria-hidden="true"></i>Crear {{ $one }}</a>
    </div>
    <section class="panel">
        <table class="stack" v-if="visibleRows.length">
            <thead><tr>@foreach ($columns as $label => $field)<th>{{ $label }}</th>@endforeach<th><span class="sr-only">Acciones</span></th></tr></thead>
            <tbody>
                <tr v-for="row in visibleRows" :key="row.{{ $key }}">
                    @foreach ($columns as $label => $field)
                        <td data-label="{{ $label }}" v-text="row.{{ $field }}"></td>
                    @endforeach
                    <td class="actions">
                        @isset($statusUrl)
                            <span class="hint" v-if="!row.puede_gestionar"><i class="i i-lock-outline" aria-hidden="true"></i> Solo un administrador</span>
                            <template v-else>
                                <a class="btn icon" :href="'{{ url($deleteUrl) }}/' + row.{{ $key }}" data-dialog-form title="Editar" :aria-label="'Editar ' + row.{{ $nameField }}"><i class="i i-pencil-outline" aria-hidden="true"></i></a>
                                <button type="button" class="btn icon" v-if="!row.es_propio" @click="toggleStatus(row)" :title="row.estado == 1 ? 'Habilitar' : 'Deshabilitar'" :aria-label="(row.estado == 1 ? 'Habilitar ' : 'Deshabilitar ') + row.{{ $nameField }}"><i class="i" :class="row.estado == 1 ? 'i-account-check-outline' : 'i-account-off-outline'" aria-hidden="true"></i></button>
                                <button type="button" class="btn icon danger" v-if="!row.es_propio" @click="remove(row, row.{{ $nameField }})" title="Eliminar" :aria-label="'Eliminar ' + row.{{ $nameField }}"><i class="i i-trash-can-outline" aria-hidden="true"></i></button>
                            </template>
                        @else
                            <a class="btn icon" :href="'{{ url($deleteUrl) }}/' + row.{{ $key }}" data-dialog-form title="Editar" :aria-label="'Editar ' + row.{{ $nameField }}"><i class="i i-pencil-outline" aria-hidden="true"></i></a>
                            <button type="button" class="btn icon danger" @click="remove(row, row.{{ $nameField }})" title="Eliminar" :aria-label="'Eliminar ' + row.{{ $nameField }}"><i class="i i-trash-can-outline" aria-hidden="true"></i></button>
                        @endisset
                    </td>
                </tr>
            </tbody>
        </table>
        <div class="empty" v-else>
            <p v-if="status === 'loading'">Cargando…</p>
            <p v-else-if="status === 'failed'">No se pudo cargar la lista. Recargue la página.</p>
            <p v-else>No hay registros que coincidan.</p>
        </div>
    </section>
</div>
