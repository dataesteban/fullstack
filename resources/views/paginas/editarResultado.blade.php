@extends('layouts.app')

@section('contentApp')
<div class="page">
    <div class="page-head">
        <div class="title">
            <a class="btn icon" href="{{ url('/resultado') }}" aria-label="Volver"><i class="i i-arrow-left" aria-hidden="true"></i></a>
            <h1>Editar resultado, muestra #{{ $resultado->id_muestra }}</h1>
        </div>
    </div>
    @if ($sample !== null)
        <p class="muted">{{ $client->NombreCompleto ?? 'Sin cliente' }}, {{ $sample->punto_muestreo }}. Muestreo del {{ \App\Presenters\Format::date($sample->fecha_muestreo) }}.</p>
    @endif
    @include('paginas.partials.result-form', [
        'action' => url('/resultadoUpdate/' . $resultado->id_resultado),
        'date' => old('fecha_rrecepcion', $resultado->fecha_resultado),
    ])
</div>
@endsection
