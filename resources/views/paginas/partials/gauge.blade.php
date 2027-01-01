@php($scale = $reading->locateOnScale())
@if ($scale !== null)
    <div class="gauge" aria-hidden="true">
        <span class="range" style="left: {{ $scale['left'] }}%; width: {{ $scale['width'] }}%"></span>
        @if ($scale['mark'] !== null)
            <span class="value {{ $reading->getState() === 'failed' ? 'out' : '' }}" style="left: {{ $scale['mark'] }}%"></span>
        @endif
    </div>
@endif
