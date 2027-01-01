@extends('layouts.app')

@section('content')
<form class="panel" method="POST" action="{{ route('login') }}" data-async data-after="{{ url('/home') }}">
    @csrf
    <div class="login-bar">
        <p class="logo"><i class="i i-water" aria-hidden="true"></i>h2o-lab</p>
        <button type="button" class="btn icon" data-theme-toggle aria-label="Cambiar tema" title="Cambiar tema"><i class="i i-weather-night" aria-hidden="true"></i></button>
    </div>
    <h1 class="sr-only">Iniciar sesión</h1>
    <p class="muted">Laboratorio de calidad del agua</p>
    <div class="field">
        <label for="email">Correo</label>
        <input id="email" type="email" name="email" value="{{ is_string(old('email')) ? old('email') : '' }}" required autocomplete="username" autofocus @error('email') aria-invalid="true" @enderror>
        @include('paginas.partials.field-error', ['field' => 'email'])
    </div>
    <div class="field">
        <label for="password">Contraseña</label>
        <input id="password" type="password" name="password" required autocomplete="current-password" @error('password') aria-invalid="true" @enderror>
        @include('paginas.partials.field-error', ['field' => 'password'])
    </div>
    <label class="check"><input type="checkbox" name="remember" @if (old('remember')) checked @endif> Mantener la sesión iniciada</label>
    <button type="submit" class="btn primary block">Iniciar sesión</button>
    <p class="hint">¿Olvidó su contraseña? Pida a un administrador que la cambie.</p>
</form>
@endsection
