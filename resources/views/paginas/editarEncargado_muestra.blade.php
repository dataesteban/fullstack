@extends('layouts.app')

@section('contentApp')
<div class="page narrow">
    <div class="page-head">
        <div class="title">
            <a class="btn icon" href="{{ url('/encargado_muestra') }}" aria-label="Volver"><i class="i i-arrow-left" aria-hidden="true"></i></a>
            <h1>Editar encargado</h1>
        </div>
    </div>
    <section class="panel"><div class="body">@include('paginas.forms.supervisor')</div></section>
</div>
@endsection
