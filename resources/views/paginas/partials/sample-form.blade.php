{{-- Alta y edición de muestra. Espera: action, sample (o null), client, departments, municipalities. --}}
@php
    $value = function (string $field, $default = '') use ($sample) {
        return old($field, $sample === null ? $default : $sample->{$field});
    };
    $today = now('America/Bogota')->toDateString();
    $now = now('America/Bogota')->format('H:i');
    $types = ['Simple' => 'Simple', 'Compuesta' => 'Compuesta', 'Integrada' => 'Integrada'];
    $fieldData = [
        'Caudal' => 'Caudal', 'Temperatura' => 'Temperatura', 'PH' => 'pH en campo',
        'Conductividad' => 'Conductividad en campo', 'Volumen' => 'Volumen', 'Tiempo' => 'Tiempo',
    ];
@endphp
@include('paginas.partials.errors')
<form class="panel" method="POST" action="{{ $action }}" data-sample-form data-async data-after="{{ url('/tomaMuestras') }}" data-lookup-url="{{ url('/clientePorDocumento') }}" novalidate v-pre>
    @csrf
    @if ($sample !== null)
        @method('PUT')
    @endif
    <div class="body form-stack">
        <fieldset class="form-section">
            <h2>Cliente</h2>
            <div class="form-grid">
                @include('paginas.partials.client-lookup', ['documentNumber' => $value('documento')])
            </div>
        </fieldset>
        <fieldset class="form-section">
            <h2>Muestra</h2>
            <div class="form-grid">
                @include('ui.field', ['name' => 'tipo_muestra', 'label' => 'Tipo de muestra', 'value' => $value('tipo_muestra'), 'options' => $types, 'placeholder' => 'Seleccione uno...', 'attributes' => 'required'])
                @include('ui.field', ['name' => 'punto_muestreo', 'label' => 'Punto de muestreo', 'value' => $value('punto_muestreo'), 'class' => 'wide', 'attributes' => 'maxlength="100" required'])
                <span></span>
                @include('ui.field', ['name' => 'fecha_muestreo', 'label' => 'Fecha de muestreo', 'type' => 'date', 'value' => $value('fecha_muestreo', $today), 'attributes' => 'required'])
                @include('ui.field', ['name' => 'hora_muestreo', 'label' => 'Hora de muestreo', 'type' => 'time', 'value' => $value('hora_muestreo', $now), 'attributes' => 'required'])
                @include('ui.field', ['name' => 'fecha_rrecepcion', 'label' => 'Fecha de recepción', 'type' => 'date', 'value' => $value('fecha_rrecepcion', $today), 'attributes' => 'required'])
                @include('ui.field', ['name' => 'hora_rrecepcion', 'label' => 'Hora de recepción', 'type' => 'time', 'value' => $value('hora_rrecepcion', $now), 'attributes' => 'required'])
            </div>
        </fieldset>
        <fieldset class="form-section">
            <h2>Lugar</h2>
            <div class="form-grid">
                @include('paginas.partials.sample-location', [
                    'departmentId' => $value('id_departamento'), 'municipalityId' => $value('id_municipio'),
                ])
                @include('ui.field', ['name' => 'direccion', 'label' => 'Dirección', 'value' => $value('direccion'), 'class' => 'wide', 'attributes' => 'maxlength="100" required'])
                @include('ui.field', ['name' => 'latitud', 'label' => 'Latitud', 'value' => $value('latitud'), 'attributes' => 'inputmode="decimal" maxlength="20" required'])
                @include('ui.field', ['name' => 'longitud', 'label' => 'Longitud', 'value' => $value('longitud'), 'attributes' => 'inputmode="decimal" maxlength="20" required'])
                @include('ui.field', ['name' => 'altitud', 'label' => 'Altitud (m)', 'value' => $value('altitud'), 'attributes' => 'inputmode="decimal" maxlength="20" required'])
            </div>
        </fieldset>
        <fieldset class="form-section">
            <h2>Datos de campo (opcionales)</h2>
            <div class="form-grid">
                @foreach ($fieldData as $name => $label)
                    @include('ui.field', ['name' => $name, 'label' => $label, 'value' => $value($name), 'attributes' => 'maxlength="100"'])
                @endforeach
                <div class="field wide">
                    <label for="Observaciones">Observaciones</label>
                    <textarea id="Observaciones" name="Observaciones" rows="3" maxlength="300">{{ $value('Observaciones') }}</textarea>
                    @include('paginas.partials.field-error', ['field' => 'Observaciones'])
                </div>
            </div>
        </fieldset>
        <div class="actions-bar">
            <a class="btn" href="{{ url('/tomaMuestras') }}">Cancelar</a>
            <button type="submit" class="btn primary">{{ $sample === null ? 'Guardar muestra' : 'Guardar cambios' }}</button>
        </div>
    </div>
</form>
