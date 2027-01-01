@extends('layouts.app')

@section('contentApp')
<div class="page">
    <div class="page-head">
        <div class="title">
            <a class="btn icon" href="{{ url('/tomaMuestras') }}" aria-label="Volver"><i class="i i-arrow-left" aria-hidden="true"></i></a>
            <h1>Muestra #{{ $sample->id_muestra }}</h1>
        </div>
        <div class="toolbar">
            <a class="btn" href="{{ url('/tomaMuestras/' . $sample->id_muestra) }}"><i class="i i-pencil-outline" aria-hidden="true"></i>Editar</a>
            @if ($hasResult)
                <a class="btn primary" href="{{ url('/resultadoVerMas/' . $sample->id_muestra) }}"><i class="i i-eye-outline" aria-hidden="true"></i>Ver resultado</a>
            @else
                <a class="btn primary" href="{{ url('/registro_resultado_muestra/' . $sample->id_muestra) }}"><i class="i i-clipboard-check-outline" aria-hidden="true"></i>Registrar resultado</a>
            @endif
        </div>
    </div>
    <section class="panel"><div class="body">@include('paginas.partials.sample-data')</div></section>
</div>
@endsection
