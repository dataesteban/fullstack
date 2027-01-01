{{-- Correo con el informe. Espera: sampleId, client, resultId, inDialog. --}}
<form class="form-stack" method="POST" action="{{ url('/sendbasicemail') }}" enctype="multipart/form-data" novalidate
      data-mail-form data-after="{{ url('/resultado') }}" data-maximum-bytes="{{ \App\Http\Requests\MailRequest::MAX_ATTACHMENT_KILOBYTES * 1024 }}" v-pre>
    @csrf
    <input type="hidden" name="id_resultado" value="{{ old('id_resultado', $resultId) }}">
    <div class="form-stack" data-form-body>
        @include('paginas.partials.errors')
        @include('ui.field', ['name' => 'name', 'label' => 'Nombre del destinatario', 'value' => old('name', $client->NombreCompleto ?? ''), 'attributes' => 'maxlength="100" required'])
        @include('ui.field', ['name' => 'email', 'label' => 'Correo del destinatario', 'type' => 'email', 'value' => old('email', $client->Correo ?? ''), 'attributes' => 'maxlength="100" required'])
        @include('ui.field', ['name' => 'subject', 'label' => 'Asunto', 'value' => old('subject', "Resultado del análisis de agua, muestra #{$sampleId}"), 'attributes' => 'maxlength="150" required'])
        <div class="field">
            <label for="archivo">Informe en PDF</label>
            <input id="archivo" type="file" name="archivo" accept="application/pdf,.pdf" aria-describedby="archivo-help" required>
            <span class="hint" id="archivo-help">Solo PDF, máximo 2 MB. Descargue el informe, revíselo y adjúntelo.</span>
            <div class="file-info" data-file-info hidden></div>
            @include('paginas.partials.field-error', ['field' => 'archivo'])
        </div>
    </div>
    <p class="sending" data-sending role="status" hidden><i class="i i-loading" aria-hidden="true"></i>Enviando el correo…</p>
    <div class="actions-bar">
        @if ($inDialog)
            <button type="button" class="btn" data-mail-close>Cancelar</button>
        @else
            <a class="btn" href="{{ url('/resultado') }}">Cancelar</a>
        @endif
        <button type="submit" class="btn primary"><i class="i i-send" aria-hidden="true"></i>Enviar correo</button>
    </div>
</form>
