@extends('layouts.app')

@section('usesVue', 'si')

@section('contentApp')
@include('paginas.partials.record-list', [
    'title' => 'Encargados', 'one' => 'encargado', 'source' => '/encargado_muestraBuscar/-', 'deleteUrl' => '/encargado_muestra',
    'createUrl' => '/registrarEncargado_muestra', 'key' => 'id_encargado', 'nameField' => 'Nombre_completo',
    'columns' => ['Nombre' => 'Nombre_completo', 'Cargo' => 'Cargo', 'Género' => 'Genero', 'Correo' => 'Correo', 'Teléfono' => 'Telefono'],
])
@endsection
