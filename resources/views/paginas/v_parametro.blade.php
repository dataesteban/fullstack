@extends('layouts.app')

@section('usesVue', 'si')

@section('contentApp')
@include('paginas.partials.record-list', [
    'title' => 'Parámetros', 'one' => 'parámetro', 'source' => '/parametroBuscar/-', 'deleteUrl' => '/parametro',
    'createUrl' => '/registrarParametro', 'key' => 'id_parametro', 'nameField' => 'Nom_parametro',
    'columns' => ['Parámetro' => 'Nom_parametro', 'Unidad' => 'Unidad_medida', 'Método' => 'metodo', 'Valor aceptable' => 'limite', 'Puntaje IRCA' => 'puntaje'],
])
@endsection
