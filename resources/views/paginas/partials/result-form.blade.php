{{-- Valores medidos con el IRCA en vivo. Espera: action, date, readings, evaluation, problem. --}}
@include('paginas.partials.errors')
<form class="result-layout" method="POST" action="{{ $action }}" data-preview-url="{{ url('/resultado/vista-previa') }}" data-async data-after="{{ url('/resultado') }}" novalidate v-pre>
    @csrf
    @isset($sampleId)
        <input type="hidden" name="id_muestra" value="{{ $sampleId }}">
    @endisset
    <div class="form-stack">
        <section class="panel">
            <div class="body">
                @include('ui.field', ['name' => 'fecha_rrecepcion', 'label' => 'Fecha del resultado', 'type' => 'date', 'value' => $date, 'attributes' => 'required'])
            </div>
            <table class="stack">
                <thead><tr><th>Parámetro</th><th>Valor medido</th><th>Aceptable</th><th>Escala</th><th>Estado</th></tr></thead>
                <tbody>
                @foreach ($readings as $reading)
                    <tr>
                        <td data-label="Parámetro">
                            <div>
                                <label for="value-{{ $reading->getId() }}">{{ $reading->getName() }}</label>
                                <div class="hint">{{ $reading->getScore() === null ? 'No puntúa' : \App\Presenters\Format::number($reading->getScore()) . ' puntos' }}</div>
                            </div>
                        </td>
                        <td data-label="Valor medido">
                            <div class="field">
                                <input class="value-input" id="value-{{ $reading->getId() }}" name="{{ $reading->getId() }}" inputmode="decimal" autocomplete="off" value="{{ $reading->getText() }}" @error((string) $reading->getId()) aria-invalid="true" @enderror>
                                @include('paginas.partials.field-error', ['field' => $reading->getId()])
                            </div>
                        </td>
                        <td data-label="Aceptable">{{ $reading->describeLimit() }}</td>
                        <td data-label="Escala"><div data-gauge="{{ $reading->getId() }}">@include('paginas.partials.gauge', ['reading' => $reading])</div></td>
                        <td data-label="Estado"><span data-check="{{ $reading->getId() }}">@include('paginas.partials.compliance', ['state' => $reading->getState(), 'correction' => $reading->describeProblem()])</span></td>
                    </tr>
                @endforeach
                </tbody>
            </table>
        </section>
        <p class="hint">Deje vacío lo que no analizó.</p>
    </div>
    <aside class="panel">
        <header><h2>IRCA de la muestra</h2></header>
        <div class="body">
            <div data-live aria-live="polite">@include('paginas.partials.live-irca')</div>
            <button type="submit" class="btn primary block">Guardar resultado</button>
        </div>
    </aside>
</form>
