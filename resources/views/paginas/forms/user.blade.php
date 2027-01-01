@php
    $record = $record ?? null;
    $title = ($record === null ? 'Crear ' : 'Editar ') . 'usuario';
    $action = url('/users' . ($record === null ? '' : '/' . $record->getKey()));
    $roles = [1 => 'Admin. secundario', 2 => 'Administrativo'];
    if ((int) auth()->user()->Tipo_usuario === 0) {
        $roles = [0 => 'Administrador'] + $roles;
    }
    $action = $record === null ? route('register') : $action;
@endphp
<form class="form-stack" method="POST" action="{{ $action }}" data-record-form data-title="{{ $title }}" novalidate v-pre>
    @csrf
    @if ($record !== null)
        @method('PUT')
    @endif
    <div class="form-stack" data-form-body>
        @include('paginas.partials.errors')
        @include('ui.field', ['name' => 'name', 'label' => 'Nombre completo', 'value' => old('name', $record->name ?? ''), 'attributes' => 'maxlength="255" required'])
        @include('ui.field', ['name' => 'email', 'label' => 'Correo', 'value' => old('email', $record->email ?? ''), 'type' => 'email', 'attributes' => 'maxlength="255" required'])
        @include('ui.field', ['name' => 'Tipo_usuario', 'label' => 'Rol', 'value' => old('Tipo_usuario', $record->Tipo_usuario ?? ''), 'options' => $roles, 'placeholder' => 'Seleccione un rol...', 'attributes' => 'required'])
        @include('ui.field', ['name' => 'password', 'label' => $record === null ? 'Contraseña (mínimo 8 caracteres)' : 'Contraseña nueva (opcional)', 'type' => 'password', 'value' => '', 'attributes' => 'autocomplete="new-password" maxlength="72"'])
        @if ($record === null)
            @include('ui.field', ['name' => 'password_confirmation', 'label' => 'Confirmar contraseña', 'type' => 'password', 'value' => '', 'attributes' => 'autocomplete="new-password" maxlength="72"'])
        @endif
    </div>
    <div class="actions-bar">
        <a class="btn" data-cancel href="{{ url('/users') }}">Cancelar</a>
        <button type="submit" class="btn primary">Guardar</button>
    </div>
</form>
