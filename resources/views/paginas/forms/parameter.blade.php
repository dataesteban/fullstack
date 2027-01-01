@php
    $record = $record ?? null;
    $title = ($record === null ? 'Crear ' : 'Editar ') . 'parámetro';
    $action = url('/parametro' . ($record === null ? '' : '/' . $record->getKey()));
    // Cada lista conserva el valor guardado aunque no esté entre las opciones usuales
    $choices = function (string $field, array $usual) use ($record) {
        $current = old($field, $record->{$field} ?? '');
        $all = array_filter(array_merge($usual, [is_string($current) ? $current : '']), 'strlen');

        return array_combine($all, $all);
    };
    $keys = \App\Irca\Measurements::KEYS;
    $isResolution = $record !== null && $record->puntaje_irca !== null;
    $hasKnownKey = $record === null || $record->nom_bd === null || in_array($record->nom_bd, $keys, true);
@endphp
<form class="form-stack" method="POST" action="{{ $action }}" data-record-form data-title="{{ $title }}" novalidate v-pre>
    @csrf
    @if ($record !== null)
        @method('PUT')
    @endif
    <div class="form-stack" data-form-body>
        @include('paginas.partials.errors')
        @include('ui.field', ['name' => 'Nom_parametro', 'label' => 'Parámetro', 'value' => old('Nom_parametro', $record->Nom_parametro ?? ''), 'placeholder' => 'Seleccione uno...', 'attributes' => 'required',
            'options' => $choices('Nom_parametro', ['pH (in situ)', 'Conductividad (in situ)', 'Cloro residual libre (in situ)', 'Turbiedad', 'Color aparente', 'Coliformes totales', 'E-coli'])])
        @include('ui.field', ['name' => 'Unidad_medida', 'label' => 'Unidad', 'value' => old('Unidad_medida', $record->Unidad_medida ?? ''), 'placeholder' => 'Seleccione uno...', 'attributes' => 'required',
            'options' => $choices('Unidad_medida', ['PH', 'us/cm', 'mg/L', 'UNT', 'UPC', 'UFC/100mL'])])
        @include('ui.field', ['name' => 'metodo', 'label' => 'Método', 'value' => old('metodo', $record->metodo ?? ''), 'placeholder' => 'Seleccione uno...', 'attributes' => 'required',
            'options' => $choices('metodo', ['Electrometrico', 'Fotometrico', 'Nefelometrico', 'Espectrofotometrico', 'Filtracion por membrana'])])
        @include('ui.field', ['name' => 'minimo', 'label' => 'Mínimo', 'value' => old('minimo', $record->minimo ?? ''), 'attributes' => 'inputmode="decimal" required'])
        @include('ui.field', ['name' => 'maximo', 'label' => 'Máximo', 'value' => old('maximo', $record->maximo ?? ''), 'attributes' => 'inputmode="decimal" required'])
        @if ($isResolution)
            <p class="hint">Parámetro de la Resolución 2115: {{ $record->puntaje_irca }} puntos. Se editan sus límites, pero el puntaje y el dato que mide no cambian.</p>
        @else
            @if ($hasKnownKey)
                @include('ui.field', ['name' => 'nom_bd', 'label' => 'Dato del resultado que mide', 'value' => old('nom_bd', $record->nom_bd ?? ''), 'placeholder' => 'Ninguno', 'options' => array_combine($keys, $keys)])
            @endif
            @include('ui.field', ['name' => 'puntaje_irca', 'label' => 'Puntaje IRCA (opcional)', 'value' => old('puntaje_irca', $record->puntaje_irca ?? ''), 'attributes' => 'inputmode="decimal"'])
        @endif
    </div>
    <div class="actions-bar">
        <a class="btn" data-cancel href="{{ url('/parametro') }}">Cancelar</a>
        <button type="submit" class="btn primary">Guardar</button>
    </div>
</form>
