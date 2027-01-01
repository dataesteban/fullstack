{{-- Aviso con el que termina una acción que cambió de página; lo pinta notify.js. --}}
@php
    $generalError = isset($errors) ? $errors->first('general') : '';
    if (session('serverFailure')) {
        $flash = ['server', session('serverFailure')];
    } elseif (isset($errors) && array_diff($errors->keys(), ['general'])) {
        $flash = ['validation', \App\Presenters\Notice::VALIDATION];
    } elseif ($generalError) {
        $flash = ['rule', $generalError];
    } elseif (session('sessionEnded')) {
        $flash = ['session', session('sessionEnded')];
    } elseif (session('error')) {
        $flash = ['rule', session('error')];
    } elseif (session('status')) {
        $flash = ['success', session('status')];
    } else {
        $flash = null;
    }
@endphp
@if ($flash)
    <div data-flash="{{ $flash[1] }}" data-kind="{{ $flash[0] }}" v-pre hidden></div>
    {{-- Sin JavaScript se ve aquí; los errores de un formulario ya los lista su propia plantilla --}}
    @unless (isset($errors) && $errors->any())
        <noscript><p class="alert {{ $flash[0] === 'success' ? 'success' : 'danger' }}" v-pre>{{ $flash[1] }}</p></noscript>
    @endunless
@endif
