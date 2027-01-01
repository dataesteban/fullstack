@extends('layouts.app')

@section('contentApp')
<div class="page">
    <div class="page-head">
        <div class="title">
            <a class="btn icon" href="{{ url('/tomaMuestras?estado=pendientes') }}" aria-label="Volver"><i class="i i-arrow-left" aria-hidden="true"></i></a>
            <h1>Registrar resultado, muestra #{{ $id_muestra }}</h1>
        </div>
    </div>
    @if ($sample !== null)
        <p class="muted">{{ $client->NombreCompleto ?? 'Sin cliente' }}, {{ $sample->punto_muestreo }}. Muestreo del {{ \App\Presenters\Format::date($sample->fecha_muestreo) }}.</p>
    @endif
    @include('paginas.partials.result-form', [
        'action' => url('/v_resultadoStore'),
        'sampleId' => $id_muestra,
        'date' => old('fecha_rrecepcion', now('America/Bogota')->toDateString()),
    ])
</div>
@endsection
