@if ($irca === null)
    <p class="verdict muted"><i class="i i-clock-outline" aria-hidden="true"></i>Sin veredicto</p>
@else
    @php($badge = \App\Presenters\RiskBadge::describeLevel($level))
    <p class="verdict {{ $badge['key'] }}"><i class="i i-{{ $badge['icon'] }}" aria-hidden="true"></i>{{ $isSuitable ? 'Apta' : 'No apta' }} para consumo</p>
@endif
