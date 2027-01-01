@extends('layouts.app')

@section('usesVue', 'si')

@section('contentApp')
@include('paginas.partials.record-list', [
    'title' => 'Usuarios', 'one' => 'usuario', 'source' => '/usersBuscar/-', 'deleteUrl' => '/users',
    'createUrl' => '/registrarUsers', 'key' => 'id', 'nameField' => 'name', 'statusUrl' => '/desactivar',
    'columns' => ['Nombre' => 'name', 'Correo' => 'email', 'Rol' => 'rol', 'Estado' => 'estado_nombre'],
])
@endsection
