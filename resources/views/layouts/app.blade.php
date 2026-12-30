<!doctype html>
<html lang="{{ str_replace('_', '-', app()->getLocale()) }}">

<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">

    <!-- CSRF Token -->
    <meta name="csrf-token" content="{{ csrf_token() }}">

    <title>{{ config('app.name', 'Laravel') }}</title>

    <!-- Scripts -->
    <script src="{{ asset('js/app.js') }}" defer></script>

    <!-- Fonts -->
    <link rel="dns-prefetch" href="//fonts.gstatic.com">
    <link href="https://fonts.googleapis.com/css?family=Nunito" rel="stylesheet">

    <!-- Styles -->
    <link href="{{ asset('css/app.css') }}" rel="stylesheet">
    <link rel='stylesheet' href='https://cdn.jsdelivr.net/npm/bootstrap-icons@1.7.2/font/bootstrap-icons.css'>    
</head>

<body>
    <div id="app">
        <nav class="navbar navbar-expand-md sticky-top" style="background-color: #17202A; z-index: 1030; border-bottom: none; box-shadow: none;">
            <div class="container-fluid px-4">
                <a class="navbar-brand d-flex align-items-center" style="color:White; font-weight:700; font-size:1.2rem; letter-spacing:0.5px;" href="{{ url('/home') }}">
                    <i class="bi bi-droplet-fill" style="color:#3ea8e0; margin-right:7px; font-size:1.1rem;"></i>
                    H2O-LAB
                </a>
                <button class="navbar-toggler" type="button" data-toggle="collapse" data-target="#navbarSupportedContent" aria-controls="navbarSupportedContent" aria-expanded="false" aria-label="{{ __('Toggle navigation') }}">
                    <span class="navbar-toggler-icon"></span>
                </button>

                <div class="collapse navbar-collapse">
                    @auth
                        @if(Auth::user()->estado == 0)
                            <nav class="navbar navbar-expand-md  shadow-sm ">

                                <div class="collapse navbar-collapse" id="navbarSupportedContent">
                                    <!-- Left Side Of Navbar -->
                                    <ul class="navbar-nav mr-auto">

                                        @if(auth()->user()->Tipo_usuario == 0 || auth()->user()->Tipo_usuario == 1)
                                        <li class="nav-item dropdown">
                                            <a class="nav-link dropdown-toggle" href="#" id="navbarDropdownMenuLink" role="button" data-toggle="dropdown" aria-haspopup="true" aria-expanded="false">
                                                CLIENTES
                                            </a>
                                            <div class="dropdown-menu" aria-labelledby="navbarDropdownMenuLink">
                                                <a class="dropdown-item" href="{{url('/usuario_cliente')}}"><i class="bi bi-cloud-plus"> {{ __('Listar Clientes')}}</i></a>
                                            </div>
                                        </li>
                                        @endif

                                        @if(auth()->user()->Tipo_usuario == 0 || auth()->user()->Tipo_usuario == 1)
                                        <li class="nav-item dropdown">
                                            <a class="nav-link dropdown-toggle" href="#" id="navbarDropdownMenuLink" role="button" data-toggle="dropdown" aria-haspopup="true" aria-expanded="false">
                                                USUARIO DEL SISTEMA
                                            </a>
                                            <div class="dropdown-menu" aria-labelledby="navbarDropdownMenuLink">
                                                <a class="dropdown-item" href="{{url('/users')}}"><i class="bi bi-cloud-plus"> {{ __('Listar Usuario Del Sistema')}}</i></a>
                                            </div>
                                        </li>
                                        @endif

                                        <li class="nav-item dropdown">
                                            <a class="nav-link dropdown-toggle" href="#" id="navbarDropdownMenuLink" role="button" data-toggle="dropdown" aria-haspopup="true" aria-expanded="false">
                                                RESULTADO
                                            </a>
                                            <div class="dropdown-menu" aria-labelledby="navbarDropdownMenuLink">
                                                <a class="dropdown-item" href="{{url('/resultado')}}"><i class="bi bi-cloud-plus"> {{ __('Listar Resultado')}}</i></a>
                                            </div>
                                        </li>

                                        <li class="nav-item dropdown">
                                            <a class="nav-link dropdown-toggle" href="#" id="navbarDropdownMenuLink" role="button" data-toggle="dropdown" aria-haspopup="true" aria-expanded="false">
                                                MUESTRA
                                            </a>
                                            <div class="dropdown-menu" aria-labelledby="navbarDropdownMenuLink">
                                                <a class="dropdown-item" href="{{url('/tomaMuestras')}}"><i class="bi bi-cloud-plus"> Listar Muestras</i></a>
                                                @if(auth()->user()->Tipo_usuario == 0 || auth()->user()->Tipo_usuario == 1)
                                                <a class="dropdown-item" href="{{url('/tomaMuestraAgregar')}}"><i class="bi bi-cloud-plus"> Agregar Muestra</i></a>
                                                @endif
                                            </div>
                                        </li>

                                        @if(auth()->user()->Tipo_usuario == 0 || auth()->user()->Tipo_usuario == 1)
                                        <li class="nav-item dropdown">
                                            <a class="nav-link dropdown-toggle" href="#" id="navbarDropdownMenuLink" role="button" data-toggle="dropdown" aria-haspopup="true" aria-expanded="false">
                                                PARÁMETROS
                                            </a>
                                            <div class="dropdown-menu" aria-labelledby="navbarDropdownMenuLink">
                                                <a class="dropdown-item" href="{{url('/parametro')}}"><i class="bi bi-cloud-plus"> Listar Parámetros</i></a>
                                            </div>
                                        </li>
                                        <li class="nav-item dropdown">
                                            <a class="nav-link dropdown-toggle" href="#" id="navbarDropdownMenuLink" role="button" data-toggle="dropdown" aria-haspopup="true" aria-expanded="false">
                                                ENCARGADOS
                                            </a>
                                            <div class="dropdown-menu" aria-labelledby="navbarDropdownMenuLink">
                                                <a class="dropdown-item" href="{{url('/encargado_muestra')}}"><i class="bi bi-cloud-plus"> Listar Encargados</i></a>
                                            </div>
                                        </li>
                                        @endif
                                            
                                        <li class="nav-item dropdown">
                                            <!-- <a class="nav-link dropdown-toggle bi bi-arrow-right-circle-fill" data-toggle="dropdown" href="#" id="navbarDropdownMenuLink" role="button" aria-haspopup="true" aria-expanded="false">TOMAS</a> -->
                                        <div class="dropdown-menu" aria-lebelledby="navbarDropdownMenuLink">
                                                <!-- <a class="nav-link dropdown-toggle bi"class="dropdown-item " href="{{url('/usuario_cliente')}}"><i class="bi bi-cloud-plus">{{ __('Listar Clientes')}}</i></a> -->
                                                <!-- <a class="dropdown-item " href="{{url('/parametro')}}"><i class="bi bi-cloud-plus">{{ __('Listar Parametros')}}</i></a> -->
                                                <!-- <a class="dropdown-item " href="{{url('/users')}}"><i class="bi bi-cloud-plus">{{ __('Listar Usuario Del Sistema')}}</i></a> -->
                                                <!-- <a class="dropdown-item " href="{{url('/resultado')}}"><i class="bi bi-cloud-plus">{{ __('Listar Resultado')}}</i></a> -->
                                                <!-- <a class="dropdown-item" href="{{url('/tomaMuestras')}}"><i class="bi bi-cloud-plus">Listar Muestras</i></a>
                                                <a class="dropdown-item" href="{{url('/tomaMuestraAgregar')}}"><i class="bi bi-cloud-plus">Agregar Muestra</i></a> -->

                                        </li>

                                    </ul>
                            </nav>
                        @endif
                    @endauth

                    <!-- Right Side Of Navbar -->
                    <ul class="navbar-nav ml-auto">
                        <!-- Authentication Links -->
                        @guest
                        <li class="nav-item">
                            <a class="nav-link" href="{{ route('login') }}">{{ __('INICIAR SESION') }}</a>
                        </li>
                        @if (Route::has('register'))
                        <li class="nav-item">
                            <!-- <a class="nav-link" href="{{ route('register') }}">{{ __('REGISTRARSE') }}</a> -->
                        </li>
                        @endif
                        @else

                            <li class="nav-item dropdown">
                                <a id="navbarDropdown" class="nav-link dropdown-toggle d-flex align-items-center" href="#" role="button" data-toggle="dropdown" aria-haspopup="true" aria-expanded="false" v-pre>
                                    <i class="bi bi-person-circle" style="font-size:1.3rem; color:#3ea8e0;"></i>
                                    <span style="border-left: 1px solid rgba(255,255,255,0.18); height:18px; margin: 0 10px;"></span>
                                    {{ Auth::user()->name }}
                                </a>

                                <div class="dropdown-menu dropdown-menu-right" aria-labelledby="navbarDropdown">
                                    <a class="dropdown-item" href="{{ route('logout') }}" onclick="event.preventDefault();
                                                        document.getElementById('logout-form').submit();">
                                        {{ __('CERRAR SESION') }}
                                    </a>

                                    <form id="logout-form" action="{{ route('logout') }}" method="POST" class="d-none">
                                        @csrf
                                    </form>
                                </div>
                            </li>

                        @endguest
                    </ul>
                </div>
            </div>
        </nav>
        @auth
            @if(Auth::user()->estado == 0)
                <main class="py-4">
                    @yield('contentApp')
                </main>
            @endif
            @if(Auth::user()->estado == 1)
                <main class="py-4">
                    <h3 class="w-100 text-center">Usuario Deshabilitado</h3>
                </main>
            @endif
        @endauth
        @guest
            <main class="py-4">
                @yield('content')
            </main>
        @endguest

        @auth
            @if(Auth::user()->estado == 0)
            <div id="sidenav" style="
                position: fixed;
                top: 50%;
                right: 0;
                transform: translateY(-50%);
                background-color: #17202A;
                border-radius: 8px 0 0 8px;
                padding: 10px 8px;
                z-index: 1020;
                display: flex;
                flex-direction: column;
                gap: 6px;
                box-shadow: -2px 0 8px rgba(0,0,0,0.3);
            ">
                <a href="{{ url('/home') }}" data-toggle="tooltip" data-placement="left" title="Inicio" style="color:white; text-align:center; text-decoration:none;">
                    <i class="bi bi-house-fill" style="font-size:22px;"></i>
                </a>
                <hr style="border-color:#ffffff33; margin:4px 0;">
                @if(auth()->user()->Tipo_usuario == 0 || auth()->user()->Tipo_usuario == 1)
                <a href="{{ url('/usuario_cliente') }}" data-toggle="tooltip" data-placement="left" title="Clientes" style="color:white; text-align:center; text-decoration:none;">
                    <i class="bi bi-people-fill" style="font-size:22px;"></i>
                </a>
                @endif
                <a href="{{ url('/tomaMuestras') }}" data-toggle="tooltip" data-placement="left" title="Muestras" style="color:white; text-align:center; text-decoration:none;">
                    <i class="bi bi-droplet-fill" style="font-size:22px;"></i>
                </a>
                <a href="{{ url('/resultado') }}" data-toggle="tooltip" data-placement="left" title="Resultados" style="color:white; text-align:center; text-decoration:none;">
                    <i class="bi bi-bar-chart-fill" style="font-size:22px;"></i>
                </a>
                @if(auth()->user()->Tipo_usuario == 0 || auth()->user()->Tipo_usuario == 1)
                <a href="{{ url('/parametro') }}" data-toggle="tooltip" data-placement="left" title="Parámetros" style="color:white; text-align:center; text-decoration:none;">
                    <i class="bi bi-sliders" style="font-size:22px;"></i>
                </a>
                <a href="{{ url('/encargado_muestra') }}" data-toggle="tooltip" data-placement="left" title="Encargados" style="color:white; text-align:center; text-decoration:none;">
                    <i class="bi bi-person-badge-fill" style="font-size:22px;"></i>
                </a>
                <a href="{{ url('/users') }}" data-toggle="tooltip" data-placement="left" title="Usuarios del Sistema" style="color:white; text-align:center; text-decoration:none;">
                    <i class="bi bi-shield-lock-fill" style="font-size:22px;"></i>
                </a>
                @endif
            </div>
            @endif
        @endauth
    </div>
    <script>
        $(function () {
            $('[data-toggle="tooltip"]').tooltip();
        });
    </script>
</body>

</html>