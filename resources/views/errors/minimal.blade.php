<!doctype html>
<html lang="es">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>@yield('title') - H2O-LAB</title>
    <link rel="stylesheet" href="{{ asset('css/app.css') }}">
</head>
<body>
<main class="login">
    <section class="panel" role="alert">
        <p class="logo"><i class="i i-water" aria-hidden="true"></i>h2o-lab</p>
        <h1>@yield('code')</h1>
        <p class="alert {{ in_array(trim($__env->yieldContent('code')), ['419'], true) ? 'warning' : 'danger' }}">
            <i class="i i-{{ trim($__env->yieldContent('code')) === '419' ? 'logout' : 'alert-octagon-outline' }}" aria-hidden="true"></i>
            <span>@yield('message')</span>
        </p>
        <a class="btn primary block" href="{{ url('/') }}">Volver al inicio</a>
    </section>
</main>
</body>
</html>
