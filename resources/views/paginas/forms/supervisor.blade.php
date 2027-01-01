@php
    $record = $record ?? null;
    $title = ($record === null ? 'Crear ' : 'Editar ') . 'encargado';
    $action = url('/encargado_muestra' . ($record === null ? '' : '/' . $record->getKey()));
@endphp
<form class="form-stack" method="POST" action="{{ $action }}" data-record-form data-title="{{ $title }}" novalidate v-pre>
    @csrf
    @if ($record !== null)
        @method('PUT')
    @endif
    <div class="form-stack" data-form-body>
        @include('paginas.partials.errors')
        @include('ui.field', ['name' => 'Nombre_completo', 'label' => 'Nombre completo', 'value' => old('Nombre_completo', $record->Nombre_completo ?? ''), 'attributes' => 'maxlength="70" required'])
        @include('ui.field', ['name' => 'Cargo', 'label' => 'Cargo', 'value' => old('Cargo', $record->Cargo ?? ''), 'placeholder' => 'Seleccione uno...', 'options' => ['aprendiz' => 'Aprendiz', 'instructor' => 'Instructor'], 'attributes' => 'required'])
        @include('ui.field', ['name' => 'Genero', 'label' => 'Género', 'value' => old('Genero', $record->Genero ?? ''), 'placeholder' => 'Seleccione uno...', 'options' => ['M' => 'M', 'F' => 'F'], 'attributes' => 'required'])
        @include('ui.field', ['name' => 'Correo', 'label' => 'Correo', 'value' => old('Correo', $record->Correo ?? ''), 'type' => 'email', 'attributes' => 'maxlength="50" required'])
        @include('ui.field', ['name' => 'Telefono', 'label' => 'Teléfono', 'value' => old('Telefono', $record->Telefono ?? ''), 'attributes' => 'inputmode="numeric" maxlength="18" required'])
    </div>
    <div class="actions-bar">
        <a class="btn" data-cancel href="{{ url('/encargado_muestra') }}">Cancelar</a>
        <button type="submit" class="btn primary">Guardar</button>
    </div>
</form>
