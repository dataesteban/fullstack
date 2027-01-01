@php
    $record = $record ?? null;
    $title = ($record === null ? 'Crear ' : 'Editar ') . 'cliente';
    $action = url('/usuario_cliente' . ($record === null ? '' : '/' . $record->getKey()));
@endphp
<form class="form-stack" method="POST" action="{{ $action }}" data-record-form data-title="{{ $title }}" novalidate v-pre>
    @csrf
    @if ($record !== null)
        @method('PUT')
    @endif
    <div class="form-stack" data-form-body>
        @include('paginas.partials.errors')
        @include('ui.field', ['name' => 'documento', 'label' => 'Documento', 'value' => old('documento', $record->documento ?? ''), 'attributes' => 'inputmode="numeric" required'])
        @include('ui.field', ['name' => 'NombreCompleto', 'label' => 'Nombre completo', 'value' => old('NombreCompleto', $record->NombreCompleto ?? ''), 'attributes' => 'maxlength="70" required'])
        @include('ui.field', ['name' => 'Genero', 'label' => 'Género', 'value' => old('Genero', $record->Genero ?? ''), 'placeholder' => 'Seleccione uno...', 'options' => ['M' => 'M', 'F' => 'F']])
        @include('ui.field', ['name' => 'Correo', 'label' => 'Correo', 'value' => old('Correo', $record->Correo ?? ''), 'type' => 'email', 'attributes' => 'maxlength="50"'])
        @include('ui.field', ['name' => 'Telefono', 'label' => 'Teléfono', 'value' => old('Telefono', $record->Telefono ?? ''), 'attributes' => 'inputmode="numeric" maxlength="18"'])
    </div>
    <div class="actions-bar">
        <a class="btn" data-cancel href="{{ url('/usuario_cliente') }}">Cancelar</a>
        <button type="submit" class="btn primary">Guardar</button>
    </div>
</form>
