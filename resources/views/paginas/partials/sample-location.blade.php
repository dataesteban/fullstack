{{-- Departamento y municipio pintados por el servidor, para conservar lo elegido si el formulario se devuelve. --}}
<div class="field">
    <label for="id_departamento">Departamento</label>
    <select name="id_departamento" id="id_departamento" required>
        <option value="">Seleccione uno...</option>
        @foreach ($departments as $department)
            <option value="{{ $department->id_departamento }}" @if ((string) $departmentId === (string) $department->id_departamento) selected @endif>{{ $department->DepNombre }}</option>
        @endforeach
    </select>
    @include('paginas.partials.field-error', ['field' => 'id_departamento'])
</div>

<div class="field">
    <label for="id_municipio">Municipio</label>
    <select name="id_municipio" id="id_municipio" required>
        <option value="">Seleccione uno...</option>
        @foreach ($municipalities->where('id_departamento', $departmentId) as $municipality)
            <option value="{{ $municipality->id_municipio }}" @if ((string) $municipalityId === (string) $municipality->id_municipio) selected @endif>{{ $municipality->CiuNombre }}</option>
        @endforeach
    </select>
    @include('paginas.partials.field-error', ['field' => 'id_municipio'])
</div>

<script type="application/json" id="municipalities">@json($municipalities)</script>
