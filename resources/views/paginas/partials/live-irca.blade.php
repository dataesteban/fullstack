@if ($readings->contains->isInvalid())
    <p class="alert warning"><i class="i i-alert-outline" aria-hidden="true"></i><span>Corrija los valores marcados</span></p>
@elseif ($problem !== null)
    <p class="alert warning"><i class="i i-alert-outline" aria-hidden="true"></i><span>{{ $problem }}</span></p>
@else
    @php
        $irca = $evaluation->getIrca();
        $level = $evaluation->getRiskLevel();
        $badge = $irca === null ? null : \App\Presenters\RiskBadge::describeLevel($level);
        $shown = $irca === null ? '—' : \App\Presenters\Format::number($irca);
        $verdictData = ['irca' => $irca, 'level' => $level, 'isSuitable' => $evaluation->getVerdict() === 'APTO'];
    @endphp
    <div class="live-full">
        <p class="reading"><strong>{{ $shown }}</strong><span>% IRCA</span></p>
        <p>
            @if ($badge !== null)
                @include('paginas.partials.chip', ['badge' => $badge])
            @else
                Escriba al menos un valor con puntaje.
            @endif
        </p>
        @include('paginas.partials.verdict', $verdictData)
        @include('paginas.partials.ruler', ['irca' => $irca, 'level' => $level])
        <p class="hint">Puntos que incumplen: {{ \App\Presenters\Format::number($evaluation->getFailedScore()) }} de {{ \App\Presenters\Format::number($evaluation->getAnalyzedScore()) }} analizados.</p>
    </div>
    <div class="live-compact">
        <div class="compact">
            <p class="reading"><strong>{{ $shown }}</strong><span>% IRCA</span></p>
            <div>
                @if ($badge !== null)
                    @include('paginas.partials.chip', ['badge' => $badge])
                @else
                    <p class="hint">Escriba al menos un valor con puntaje.</p>
                @endif
                @include('paginas.partials.verdict', $verdictData)
            </div>
        </div>
    </div>
@endif
