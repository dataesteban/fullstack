@extends('layouts.app')

<style>
* { box-sizing: border-box; }

/* Elimina el py-4 del layout solo en esta página */
#app > main { padding: 0 !important; }

.h2o-wrapper {
    height: calc(100vh - 56px);
    display: flex;
    flex-direction: column;
    background: #e8f2fb;
    overflow: hidden;
}

/* ── HERO ── */
.h2o-hero {
    flex: 0 0 58%;
    background: linear-gradient(105deg, #0d1b2e 0%, #0d1b2e 40%, #0a4a80 70%, #1278c0 100%);
    color: white;
    display: flex;
    align-items: center;
    padding: 0 56px;
    position: relative;
    overflow: hidden;
}
.h2o-hero::after {
    content: '';
    position: absolute;
    right: 0; top: 0; bottom: 0;
    width: 45%;
    background: radial-gradient(ellipse at right center, rgba(30,120,200,0.35) 0%, transparent 70%);
    pointer-events: none;
}
.h2o-hero-img {
    position: absolute;
    right: 0; top: 0;
    height: 100%;
    width: 50%;
    object-fit: cover;
    opacity: 0.55;
    pointer-events: none;
    mask-image: linear-gradient(to right, transparent 0%, rgba(0,0,0,0.6) 30%, black 100%);
    -webkit-mask-image: linear-gradient(to right, transparent 0%, rgba(0,0,0,0.6) 30%, black 100%);
}
.h2o-hero-logo {
    height: 200px;
    width: 200px;
    object-fit: cover;
    border-radius: 50%;
    background: white;
    padding: 8px;
    box-shadow: 0 8px 36px rgba(0,0,0,0.5);
    flex-shrink: 0;
    z-index: 1;
}
.h2o-hero-divider {
    width: 1px;
    height: 90px;
    background: rgba(255,255,255,0.18);
    margin: 0 36px;
    flex-shrink: 0;
    z-index: 1;
}
.h2o-hero-text { z-index: 1; }
.h2o-hero-title {
    font-size: 3.8rem;
    font-weight: 800;
    margin: 0;
    letter-spacing: -1.5px;
}
.h2o-hero-sub {
    font-size: 1.15rem;
    opacity: 0.82;
    margin: 10px 0 0;
}

/* ── CARDS ── */
.h2o-cards {
    padding: 18px 80px 18px 40px;
    display: flex;
    gap: 14px;
    flex: 1;
    align-items: flex-start;
}
.h2o-card {
    flex: 1;
    background: white;
    border-radius: 14px;
    padding: 14px 22px;
    cursor: default;
    border: 2px solid transparent;
    box-shadow: 0 2px 10px rgba(0,0,0,0.07);
    transition: border-color 0.25s, box-shadow 0.25s, transform 0.25s;
    user-select: none;
    overflow: hidden;
}
.h2o-card:hover {
    border-color: #0077be;
    box-shadow: 0 8px 24px rgba(0,119,190,0.18);
    transform: translateY(-2px);
}
.h2o-card-header {
    display: flex;
    align-items: center;
    gap: 14px;
}
.h2o-card-icon {
    font-size: 1.5rem;
    color: #0077be;
    flex-shrink: 0;
}
.h2o-card-label {
    font-weight: 600;
    font-size: 0.95rem;
    color: #1a1a2e;
}

/* Descripción dentro de la tarjeta */
.h2o-card-body {
    max-height: 0;
    overflow: hidden;
    transition: max-height 0.35s ease, opacity 0.3s ease, margin-top 0.3s ease;
    opacity: 0;
    margin-top: 0;
}
.h2o-card:hover .h2o-card-body {
    max-height: 200px;
    opacity: 1;
    margin-top: 12px;
}
.h2o-card-body ul {
    list-style: none;
    padding: 0;
    margin: 0;
    border-top: 1px solid #e8f0f7;
    padding-top: 10px;
}
.h2o-card-body ul li {
    display: flex;
    align-items: flex-start;
    gap: 8px;
    font-size: 0.82rem;
    color: #4b5563;
    line-height: 1.5;
    margin-bottom: 5px;
}
.h2o-card-body ul li::before {
    content: '';
    width: 6px;
    height: 6px;
    background: #0077be;
    border-radius: 50%;
    margin-top: 5px;
    flex-shrink: 0;
}
</style>

@auth
@section('contentApp')

<div class="h2o-wrapper">

    <div class="h2o-hero">
        <img src="{{ asset('img/hero-lab.svg') }}" class="h2o-hero-img" alt="">
        <img src="{{ asset('img/cambiar1.jpg') }}" class="h2o-hero-logo" alt="H2O-LAB">
        <div class="h2o-hero-divider"></div>
        <div class="h2o-hero-text">
            <h1 class="h2o-hero-title">H2O-LAB</h1>
            <p class="h2o-hero-sub">
                Bienvenido, <strong>{{ auth()->user()->name }}</strong>
                &mdash;
                @if(auth()->user()->Tipo_usuario == 0) Administrador
                @elseif(auth()->user()->Tipo_usuario == 1) Administrador Secundario
                @else Administrativo
                @endif
            </p>
        </div>
    </div>

    <div class="h2o-cards">
        <div class="h2o-card">
            <div class="h2o-card-header">
                <i class="bi bi-droplet-fill h2o-card-icon"></i>
                <span class="h2o-card-label">Toma de Muestras</span>
            </div>
            <div class="h2o-card-body">
                <ul>
                    <li>Registrar muestras de agua con fecha, hora y punto de muestreo</li>
                    <li>Asociar cada muestra a un cliente por documento</li>
                    <li>Clasificar por tipo: simple, compuesta o integrada</li>
                    <li>Consultar, editar y ver el detalle completo con ubicación GPS</li>
                </ul>
            </div>
        </div>

        <div class="h2o-card">
            <div class="h2o-card-header">
                <i class="bi bi-bar-chart-fill h2o-card-icon"></i>
                <span class="h2o-card-label">Resultados</span>
            </div>
            <div class="h2o-card-body">
                <ul>
                    <li>Registrar resultados de análisis fisicoquímicos por muestra</li>
                    <li>Consultar y editar resultados previamente ingresados</li>
                    <li>Exportar el resultado completo en formato PDF</li>
                    <li>Ver detalle con todos los parámetros evaluados</li>
                </ul>
            </div>
        </div>

        <div class="h2o-card">
            <div class="h2o-card-header">
                <i class="bi bi-envelope-fill h2o-card-icon"></i>
                <span class="h2o-card-label">Reportes por Correo</span>
            </div>
            <div class="h2o-card-body">
                <ul>
                    <li>Enviar resultado de análisis al correo del cliente</li>
                    <li>El correo incluye el resumen completo del análisis</li>
                    <li>Acceso directo desde el detalle de cada resultado</li>
                    <li>El cliente recibe la información sin acceso al sistema</li>
                </ul>
            </div>
        </div>
    </div>

</div>

@endsection
@endauth

@guest
@section('content')

<div class="h2o-wrapper">

    <div class="h2o-hero">
        <img src="{{ asset('img/hero-lab.svg') }}" class="h2o-hero-img" alt="">
        <img src="{{ asset('img/cambiar1.jpg') }}" class="h2o-hero-logo" alt="H2O-LAB">
        <div class="h2o-hero-divider"></div>
        <div class="h2o-hero-text">
            <h1 class="h2o-hero-title">H2O-LAB</h1>
            <p class="h2o-hero-sub">Sistema de Gestión de Análisis Hídricos</p>
        </div>
    </div>

    <div class="h2o-cards">
        <div class="h2o-card">
            <div class="h2o-card-header">
                <i class="bi bi-droplet-fill h2o-card-icon"></i>
                <span class="h2o-card-label">Toma de Muestras</span>
            </div>
            <div class="h2o-card-body">
                <ul>
                    <li>Registrar muestras de agua con fecha, hora y punto de muestreo</li>
                    <li>Asociar cada muestra a un cliente por documento</li>
                    <li>Clasificar por tipo: simple, compuesta o integrada</li>
                    <li>Consultar, editar y ver el detalle completo con ubicación GPS</li>
                </ul>
            </div>
        </div>

        <div class="h2o-card">
            <div class="h2o-card-header">
                <i class="bi bi-bar-chart-fill h2o-card-icon"></i>
                <span class="h2o-card-label">Resultados</span>
            </div>
            <div class="h2o-card-body">
                <ul>
                    <li>Registrar resultados de análisis fisicoquímicos por muestra</li>
                    <li>Consultar y editar resultados previamente ingresados</li>
                    <li>Exportar el resultado completo en formato PDF</li>
                    <li>Ver detalle con todos los parámetros evaluados</li>
                </ul>
            </div>
        </div>

        <div class="h2o-card">
            <div class="h2o-card-header">
                <i class="bi bi-envelope-fill h2o-card-icon"></i>
                <span class="h2o-card-label">Reportes por Correo</span>
            </div>
            <div class="h2o-card-body">
                <ul>
                    <li>Enviar resultado de análisis al correo del cliente</li>
                    <li>El correo incluye el resumen completo del análisis</li>
                    <li>Acceso directo desde el detalle de cada resultado</li>
                    <li>El cliente recibe la información sin acceso al sistema</li>
                </ul>
            </div>
        </div>
    </div>

    <div style="text-align:center; padding-bottom:20px;">
        <a href="{{ url('/login') }}" class="btn btn-primary btn-lg px-5">
            <i class="bi bi-box-arrow-in-right"></i> Iniciar sesión
        </a>
    </div>

</div>

@endsection
@endguest
