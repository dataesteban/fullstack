@extends('layouts.app')

@section('contentApp')
<div class="page narrow">
    <div class="page-head">
        <div class="title">
            <a class="btn icon" href="{{ url('/usuario_cliente') }}" aria-label="Volver"><i class="i i-arrow-left" aria-hidden="true"></i></a>
            <h1>Editar cliente</h1>
        </div>
    </div>
    <section class="panel"><div class="body">@include('paginas.forms.client')</div></section>
</div>
@endsection
