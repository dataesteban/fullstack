@extends('layouts.app')

@section('usesVue', 'si')

@section('contentApp')
@include('paginas.partials.record-list', [
    'title' => 'Clientes', 'one' => 'cliente', 'source' => '/usuario_clienteBuscar/-', 'deleteUrl' => '/usuario_cliente',
    'createUrl' => '/registrarUsuario_cliente', 'key' => 'idCliente', 'nameField' => 'NombreCompleto',
    'columns' => ['Documento' => 'documento', 'Nombre' => 'NombreCompleto', 'Género' => 'Genero', 'Correo' => 'Correo', 'Teléfono' => 'Telefono'],
])
@endsection
