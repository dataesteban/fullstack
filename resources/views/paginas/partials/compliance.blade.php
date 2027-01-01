@if ($state === 'met')
    <span class="chip none"><i class="i i-check" aria-hidden="true"></i>Cumple</span>
@elseif ($state === 'failed')
    <span class="chip high"><i class="i i-close" aria-hidden="true"></i>No cumple</span>
@elseif ($state === 'invalid')
    <span class="chip high"><i class="i i-alert-outline" aria-hidden="true"></i>{{ $correction ?? 'Escriba un número' }}</span>
@elseif ($state === 'unrated')
    <span class="muted">Sin límite válido</span>
@else
    <span class="muted">No analizado</span>
@endif
