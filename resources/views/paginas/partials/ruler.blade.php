{{-- Cinco tramos con el ancho real de cada nivel y una marca en el valor --}}
@php
    $badge = $irca === null ? null : \App\Presenters\RiskBadge::describeLevel($level);
    $bands = ['none' => 5, 'low' => 9, 'medium' => 21, 'high' => 45, 'unviable' => 20];
@endphp
<div class="ruler" role="img" aria-label="{{ $irca === null ? 'Sin IRCA' : 'IRCA ' . \App\Presenters\Format::number($irca) . ' por ciento, ' . $badge['label'] }}">
    @if ($irca !== null)
        <i class="marker" style="left: {{ min(100, max(0, $irca)) }}%"></i>
    @endif
    <div class="bands">
        @foreach ($bands as $key => $width)
            <span class="{{ $key }} {{ $badge !== null && $badge['key'] === $key ? 'active' : '' }}" style="flex: {{ $width }}"></span>
        @endforeach
    </div>
    <div class="ticks">
        @foreach ([0, 14, 35, 80, 100] as $tick)
            <b style="left: {{ $tick }}%">{{ $tick }}</b>
        @endforeach
    </div>
</div>
