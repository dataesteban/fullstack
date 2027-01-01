@extends('layouts.app')

@section('contentApp')
@php
    $format = \App\Presenters\Format::class;
    $isAdmin = in_array((int) auth()->user()->Tipo_usuario, [0, 1], true);
    $tiles = [
        ['pendientes', $pendingCount, 'pending', 'clock-outline', 'Pendiente', 'Muestras sin resultado'],
        ['resultado', $analyzedCount, 'pending', 'clipboard-check-outline', 'Con resultado', 'Analizadas'],
        ['no-aptas', $unsuitableCount, 'high', 'alert-octagon-outline', 'No aptas', 'Requieren aviso al cliente'],
    ];
@endphp
<div class="page">
    <div class="page-head">
        <h1>Inicio</h1>
        @if ($isAdmin)
            <a class="btn primary" href="{{ url('/tomaMuestraAgregar') }}"><i class="i i-plus" aria-hidden="true"></i>Registrar muestra</a>
        @endif
    </div>
    <div class="panel states">
        @foreach ($tiles as [$state, $count, $color, $iconName, $label, $note])
            <a href="{{ url('/tomaMuestras?estado=' . $state) }}">
                <strong>{{ $count }}</strong>
                <span class="chip {{ $color }}"><i class="i i-{{ $iconName }}" aria-hidden="true"></i>{{ $label }}</span>
                <small>{{ $note }}</small>
                <span class="go"><i class="i i-chevron-right" aria-hidden="true"></i></span>
            </a>
        @endforeach
    </div>
    <div class="two">
        <section class="panel">
            <header><h2>Por analizar, la más antigua primero</h2></header>
            @if ($oldestPending->isEmpty())
                <p class="empty">No hay muestras pendientes.</p>
            @else
                <table class="stack">
                    <thead><tr><th>Muestra</th><th>Cliente</th><th>Muestreo</th><th><span class="sr-only">Acciones</span></th></tr></thead>
                    <tbody>
                    @foreach ($oldestPending as $sample)
                        <tr>
                            <td data-label="Muestra"><a href="{{ url('/vistaTomaMuestras/' . $sample['id_muestra']) }}">#{{ $sample['id_muestra'] }}</a></td>
                            <td data-label="Cliente">{{ $sample['NombreCompleto'] ?? 'Sin cliente' }}</td>
                            <td data-label="Muestreo">{{ $format::date($sample['fecha_muestreo']) }}</td>
                            <td class="actions"><a class="btn" href="{{ url('/registro_resultado_muestra/' . $sample['id_muestra']) }}" aria-label="Registrar resultado de la muestra {{ $sample['id_muestra'] }}">Registrar resultado</a></td>
                        </tr>
                    @endforeach
                    </tbody>
                </table>
            @endif
        </section>
        <section class="panel">
            <header><h2>Aguas no aptas recientes</h2></header>
            @if ($recentUnsuitable->isEmpty())
                <p class="empty">Ninguna muestra analizada es no apta.</p>
            @else
                <table class="stack">
                    <thead><tr><th>Muestra</th><th>Cliente</th><th class="number">IRCA</th><th>Nivel</th></tr></thead>
                    <tbody>
                    @foreach ($recentUnsuitable as $sample)
                        <tr>
                            <td data-label="Muestra"><a href="{{ url('/resultadoVerMas/' . $sample['id_muestra']) }}">#{{ $sample['id_muestra'] }}</a></td>
                            <td data-label="Cliente">{{ $sample['NombreCompleto'] ?? 'Sin cliente' }}</td>
                            <td data-label="IRCA" class="number">{{ $format::number($sample['irca']) }} %</td>
                            <td data-label="Nivel">@include('paginas.partials.chip', ['badge' => $sample['nivel']])</td>
                        </tr>
                    @endforeach
                    </tbody>
                </table>
            @endif
        </section>
    </div>
</div>
@endsection
