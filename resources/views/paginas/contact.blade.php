@extends('layouts.app')

@section('contentApp')
<div class="page narrow">
    <div class="page-head">
        <div class="title">
            <a class="btn icon" href="{{ url('/resultado') }}" aria-label="Volver"><i class="i i-arrow-left" aria-hidden="true"></i></a>
            <h1>Enviar informe por correo</h1>
        </div>
    </div>
    <section class="panel"><div class="body">@include('paginas.partials.mail-form', ['inDialog' => false])</div></section>
</div>
@endsection
