{{-- Cliente de la muestra: el nombre solo se escribe cuando el documento no está registrado. --}}
@php($isNewClient = ! $client && (string) $documentNumber !== '')
<div class="field">
    <label for="documento">Documento</label>
    <input type="number" id="documento" name="documento" value="{{ $documentNumber }}" required>
    @include('paginas.partials.field-error', ['field' => 'documento'])
</div>

<div class="field wide">
    <label for="NombreCompleto">Nombre del cliente</label>
    <input type="text" id="NombreCompleto" name="NombreCompleto" maxlength="70"
           value="{{ $client ? $client->NombreCompleto : old('NombreCompleto') }}"
           placeholder="Se llena al ingresar el documento"
           @if (! $isNewClient) disabled @endif>
    <div id="new-client-notice" @if (! $isNewClient) hidden @endif><span class="notice">Cliente nuevo</span></div>
    @include('paginas.partials.field-error', ['field' => 'NombreCompleto'])
</div>

<noscript><p class="alert warning">Active JavaScript para registrar o editar muestras.</p></noscript>
