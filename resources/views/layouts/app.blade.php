<!doctype html>
<html lang="es">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <meta name="csrf-token" content="{{ csrf_token() }}">
    <title>H2O-LAB</title>
    <link rel="icon" href="{{ asset('favicon.ico') }}">
    <link rel="stylesheet" href="{{ mix('css/app.css') }}">
    {{-- Antes de pintar, para que el tema no parpadee --}}
    <script>
        document.documentElement.dataset.theme = localStorage.getItem('h2o-theme')
            || (matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light');
    </script>
    <script src="{{ mix('js/app.js') }}" defer></script>
</head>
<body data-login-url="{{ url('/login') }}">
{{-- Los datos guardados van bajo v-pre: solo las listas (data-list) las compila Vue y no traen datos en el HTML --}}
<div id="app">
    @auth
        @php
            $isAdmin = in_array((int) auth()->user()->Tipo_usuario, [0, 1], true);
            $roleNames = ['Administrador', 'Admin. secundario', 'Administrativo'];
            $links = [
                ['/home', 'view-dashboard-outline', 'Inicio', ['home']],
                ['/tomaMuestras', 'test-tube', 'Muestras', ['tomaMuestra*', 'vistaTomaMuestras/*']],
                ['/resultado', 'clipboard-check-outline', 'Resultados', ['resultado*', 'registro_resultado_muestra/*', 'contactoForm/*']],
            ];
            $adminLinks = [
                ['/usuario_cliente', 'account-group-outline', 'Clientes', ['usuario_cliente*', 'registrarUsuario_cliente']],
                ['/parametro', 'tune-variant', 'Parámetros', ['parametro*', 'registrarParametro']],
                ['/encargado_muestra', 'badge-account-outline', 'Encargados', ['encargado_muestra*', 'registrarEncargado_muestra']],
                ['/users', 'account-key-outline', 'Usuarios', ['users*', 'registrarUsers']],
            ];
        @endphp
        <a class="skip" href="#content">Saltar al contenido</a>
        <header class="topbar" v-pre>
            <button type="button" class="btn icon menu-button" data-menu-toggle aria-label="Abrir menú" aria-expanded="false"><i class="i i-menu" aria-hidden="true"></i></button>
            <a class="brand" href="{{ url('/home') }}"><i class="i i-water" aria-hidden="true"></i><span>h2o-lab</span></a>
            <form class="search" action="{{ url('/tomaMuestras') }}" method="get" role="search">
                <i class="i i-magnify" aria-hidden="true"></i>
                <input id="search" name="buscar" type="search" autocomplete="off" value="{{ is_string(request('buscar')) ? request('buscar') : '' }}"
                       placeholder="{{ $__env->hasSection('usesVue') ? 'Buscar en esta vista' : 'Buscar muestras' }}" aria-label="Buscar">
            </form>
            <div class="user">
                <button type="button" class="btn icon" data-theme-toggle aria-label="Cambiar tema" title="Cambiar tema"><i class="i i-weather-night" aria-hidden="true"></i></button>
                <div><span>{{ auth()->user()->name }}</span><small>{{ $roleNames[(int) auth()->user()->Tipo_usuario] ?? '' }}</small></div>
                <form action="{{ route('logout') }}" method="POST">
                    @csrf
                    <button type="submit" class="btn icon" aria-label="Cerrar sesión" title="Cerrar sesión"><i class="i i-logout" aria-hidden="true"></i></button>
                </form>
            </div>
        </header>
        @if ((int) auth()->user()->estado === 0)
            <div class="shell">
                <nav class="side" aria-label="Módulos">
                    @foreach ($links as [$path, $iconName, $label, $patterns])
                        <a href="{{ url($path) }}" @if (request()->is(...$patterns)) aria-current="page" @endif><i class="i i-{{ $iconName }}" aria-hidden="true"></i>{{ $label }}</a>
                    @endforeach
                    @if ($isAdmin)
                        <hr>
                        @foreach ($adminLinks as [$path, $iconName, $label, $patterns])
                            <a href="{{ url($path) }}" @if (request()->is(...$patterns)) aria-current="page" @endif><i class="i i-{{ $iconName }}" aria-hidden="true"></i>{{ $label }}</a>
                        @endforeach
                    @endif
                </nav>
                <main id="content" class="py-4" @hasSection('usesVue') @else v-pre @endif>
                    @include('paginas.partials.flash')
                    <noscript><p class="alert warning">Active JavaScript para usar la aplicación.</p></noscript>
                    @yield('contentApp')
                </main>
            </div>
            <footer class="status" v-pre>
                <span class="ok" data-connection data-ping="{{ url('/estado') }}"><i class="i i-check-circle-outline" aria-hidden="true"></i>Servidor: <b>Conectado</b></span>
                <span class="server">{{ request()->getHttpHost() }}</span>
            </footer>
        @else
            <main class="login"><section class="panel"><h1>Usuario deshabilitado</h1><p>Pida a un administrador que habilite su cuenta.</p></section></main>
        @endif
    @endauth
    @guest
        <main class="login" v-pre>
            @yield('content')
            @include('paginas.partials.flash')
        </main>
    @endguest
</div>
</body>
</html>
