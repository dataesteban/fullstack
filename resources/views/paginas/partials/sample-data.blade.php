{{-- Datos de la muestra. Espera: sample, client. --}}
@php
    $format = \App\Presenters\Format::class;
    $details = [
        'Documento' => $sample->documento,
        'Cliente' => $client->NombreCompleto ?? 'Sin cliente',
        'Tipo de muestra' => $sample->tipo_muestra,
        'Punto de muestreo' => $sample->punto_muestreo,
        'Dirección' => $sample->direccion,
        'Departamento' => $sample->DepNombre,
        'Municipio' => $sample->CiuNombre,
        'Muestreo' => $format::date($sample->fecha_muestreo) . ' ' . substr($sample->hora_muestreo, 0, 5),
        'Recepción' => $format::date($sample->fecha_rrecepcion) . ' ' . substr($sample->hora_rrecepcion, 0, 5),
        'Latitud' => $sample->latitud,
        'Longitud' => $sample->longitud,
        'Altitud (m)' => $sample->altitud,
    ];
    $optional = [
        'Caudal' => $sample->Caudal, 'Temperatura' => $sample->Temperatura, 'pH en campo' => $sample->PH,
        'Conductividad en campo' => $sample->Conductividad, 'Volumen' => $sample->Volumen,
        'Tiempo' => $sample->Tiempo, 'Observaciones' => $sample->Observaciones,
    ];
@endphp
<dl class="details">
    @foreach ($details + array_filter($optional) as $term => $description)
        <div><dt>{{ $term }}</dt><dd>{{ $description }}</dd></div>
    @endforeach
</dl>
