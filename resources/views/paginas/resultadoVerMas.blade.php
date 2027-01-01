@extends('layouts.app')

@section('contentApp')
@php($format = \App\Presenters\Format::class)
<div class="page">
    <div class="page-head">
        <div class="title">
            <a class="btn icon" href="{{ url('/resultado') }}" aria-label="Volver"><i class="i i-arrow-left" aria-hidden="true"></i></a>
            <h1>Resultado de la muestra #{{ $sample->id_muestra }}</h1>
        </div>
    </div>
    <p class="muted">{{ $client->NombreCompleto ?? 'Sin cliente' }}, {{ $sample->punto_muestreo }}, {{ $sample->CiuNombre }}.</p>

    @foreach ($sheets as $sheet)
        @php($result = $sheet['result'])
        <div class="page-head">
            <h2>Resultado {{ $result->id_resultado }}, analizado el {{ $format::date($result->fecha_resultado) }} por {{ $sheet['signer'] }}</h2>
            <div class="toolbar">
                <a class="btn" href="{{ url('/resultado/' . $result->id_resultado . '/informe') }}" download data-download="El informe se descargó." data-type="application/pdf"><i class="i i-file-document-outline" aria-hidden="true"></i>Informe PDF</a>
                <button type="button" class="btn primary" data-mail-open="{{ $result->id_resultado }}"><i class="i i-email-outline" aria-hidden="true"></i>Enviar por correo</button>
                <a class="btn" href="{{ url('/resultado/' . $result->id_resultado) }}"><i class="i i-pencil-outline" aria-hidden="true"></i>Editar</a>
                <button type="button" class="btn danger" data-delete-url="{{ url('/resultado/' . $result->id_resultado) }}"
                        data-after="{{ url('/resultado') }}" data-done="Registro eliminado."
                        data-confirm-title="Eliminar el resultado {{ $result->id_resultado }}"
                        data-confirm-message="No se puede deshacer. Si era el único, la muestra vuelve a quedar pendiente."><i class="i i-trash-can-outline" aria-hidden="true"></i>Eliminar</button>
            </div>
        </div>
        @foreach ($sheet['alerts'] as $alert)
            <p class="alert warning"><i class="i i-alert-outline" aria-hidden="true"></i><span>{{ $alert }}</span></p>
        @endforeach
        <section class="panel summary">
            <p class="reading"><strong>{{ $sheet['isCalculated'] ? $format::number($result->irca) : '—' }}</strong><span>% IRCA</span></p>
            <div>
                @include('paginas.partials.chip', ['badge' => $sheet['badge']])
                @include('paginas.partials.verdict', [
                    'irca' => $result->irca, 'level' => $result->nivel_riesgo, 'isSuitable' => $result->resultado === 'APTO',
                ])
                @if ($sheet['isCalculated'])
                    <p class="hint">Resolución 2115 de 2007: nivel {{ $result->nivel_riesgo }}.</p>
                @else
                    <p class="hint">Resultado anterior al cálculo automático: sin calcular. Edítelo y guárdelo para calcularlo.</p>
                @endif
            </div>
            @include('paginas.partials.ruler', ['irca' => $sheet['isCalculated'] ? (float) $result->irca : null, 'level' => $result->nivel_riesgo])
        </section>
        <section class="panel">
            <table class="stack">
                <thead><tr><th>Parámetro</th><th class="number">Valor</th><th>Aceptable</th><th>Escala</th><th>Estado</th><th class="number">Puntos</th></tr></thead>
                <tbody>
                @foreach ($sheet['readings'] as $reading)
                    <tr>
                        <td data-label="Parámetro">{{ $reading->getName() }}</td>
                        <td data-label="Valor" class="number">{{ $reading->getText() === '' ? '—' : trim($reading->getText() . ' ' . $reading->getUnit()) }}</td>
                        <td data-label="Aceptable">{{ $reading->describeLimit() }}</td>
                        <td data-label="Escala">@include('paginas.partials.gauge', ['reading' => $reading])</td>
                        <td data-label="Estado">@include('paginas.partials.compliance', ['state' => $reading->getState()])</td>
                        <td data-label="Puntos" class="number">{{ $reading->getScore() === null ? '—' : $format::number($reading->getScore()) }}</td>
                    </tr>
                @endforeach
                </tbody>
            </table>
        </section>
    @endforeach

    <section class="panel">
        <header><h2>Datos de la muestra</h2></header>
        <div class="body">@include('paginas.partials.sample-data')</div>
    </section>

    <dialog id="mail-dialog" aria-labelledby="mail-title">
        <div class="head">
            <h2 id="mail-title">Enviar informe por correo</h2>
            <button type="button" class="btn icon" data-mail-close aria-label="Cerrar"><i class="i i-close" aria-hidden="true"></i></button>
        </div>
        <div class="body">
            @include('paginas.partials.mail-form', ['sampleId' => $sample->id_muestra, 'resultId' => null, 'inDialog' => true])
        </div>
    </dialog>
</div>
@endsection
