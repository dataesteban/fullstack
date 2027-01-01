<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<style>
    body { font-family: "DejaVu Sans"; font-size: 11px; color: #111a24; }
    h1 { font-size: 18px; margin: 0; color: #002374; }
    h2 { font-size: 13px; margin: 16px 0 6px; }
    table { width: 100%; border-collapse: collapse; }
    th, td { text-align: left; padding: 4px 6px; border-bottom: 1px solid #d3dae4; vertical-align: top; }
    th { color: #4d5a69; font-weight: bold; }
    .term { color: #4d5a69; width: 28%; }
    .summary { margin-top: 12px; padding: 10px; border: 1px solid #d3dae4; }
    .summary strong { font-size: 22px; }
    .muted { color: #4d5a69; }
</style>
</head>
<body>
@php($format = \App\Presenters\Format::class)
<h1>H2O-LAB · Informe de resultado</h1>
<p class="muted">Generado el {{ $generatedAt->format('d/m/Y') }} a las {{ $generatedAt->format('H:i') }}.</p>

<h2>Resultado {{ $result->id_resultado }}</h2>
<div class="summary">
    @if ($isCalculated)
        <strong>{{ $format::number($result->irca) }} % IRCA</strong><br>
        Nivel de riesgo: {{ $badge['label'] }}<br>
        Veredicto: <b>{{ $result->resultado === 'APTO' ? 'Apta para consumo' : 'No apta para consumo' }}</b>
    @else
        IRCA sin calcular: este resultado es anterior al cálculo automático.
    @endif
</div>
<p>Fecha del resultado: {{ $format::date($result->fecha_resultado) }}. Analizado por: {{ $signer }}.</p>
<table>
    <tr><th>Parámetro</th><th>Valor</th><th>Aceptable</th><th>Estado</th></tr>
    @foreach ($readings as $reading)
        <tr>
            <td>{{ $reading->getName() }}</td>
            <td>{{ $reading->getText() === '' ? '—' : trim($reading->getText() . ' ' . $reading->getUnit()) }}</td>
            <td>{{ $reading->describeLimit() }}</td>
            <td>{{ ['met' => 'Cumple', 'failed' => 'No cumple', 'empty' => 'No analizado'][$reading->getState()] ?? '—' }}</td>
        </tr>
    @endforeach
</table>
@foreach ($alerts as $alert)
    <p>Aviso: {{ $alert }}</p>
@endforeach

<h2>Cliente</h2>
<table>
    <tr><td class="term">Nombre</td><td>{{ $client->NombreCompleto ?? 'Sin cliente' }}</td></tr>
    <tr><td class="term">Documento</td><td>{{ $client->documento ?? ($sample->documento ?? '') }}</td></tr>
    <tr><td class="term">Correo</td><td>{{ $client->Correo ?? '' }}</td></tr>
    <tr><td class="term">Teléfono</td><td>{{ $client->Telefono ?? '' }}</td></tr>
</table>

@if ($sample !== null)
    <h2>Muestra #{{ $sample->id_muestra }}</h2>
    <table>
        <tr><td class="term">Tipo</td><td>{{ $sample->tipo_muestra }}</td></tr>
        <tr><td class="term">Punto de muestreo</td><td>{{ $sample->punto_muestreo }}</td></tr>
        <tr><td class="term">Dirección</td><td>{{ $sample->direccion }}, {{ $sample->CiuNombre }}, {{ $sample->DepNombre }}</td></tr>
        <tr><td class="term">Muestreo</td><td>{{ $format::date($sample->fecha_muestreo) }} {{ substr($sample->hora_muestreo, 0, 5) }}</td></tr>
        <tr><td class="term">Recepción</td><td>{{ $format::date($sample->fecha_rrecepcion) }} {{ substr($sample->hora_rrecepcion, 0, 5) }}</td></tr>
        <tr><td class="term">Coordenadas</td><td>{{ $sample->latitud }}, {{ $sample->longitud }}; {{ $sample->altitud }} m</td></tr>
    </table>
@endif
</body>
</html>
