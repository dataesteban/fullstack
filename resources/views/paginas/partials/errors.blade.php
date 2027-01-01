{{-- Resumen del formulario. El mensaje de cada campo sale debajo de él (partials.field-error). --}}
@if ($errors->any())
    <div class="alert danger" role="alert" data-error-summary v-pre>
        <i class="i i-alert-outline" aria-hidden="true"></i>
        <div>
            @if ($errors->hasAny(['general', 'id_muestra']))
                @foreach (array_merge($errors->get('general'), $errors->get('id_muestra')) as $error)
                    <div>{{ $error }}</div>
                @endforeach
            @else
                Revise los campos marcados.
            @endif
        </div>
    </div>
@endif
