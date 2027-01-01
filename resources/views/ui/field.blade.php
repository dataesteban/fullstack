{{--
    Campo con etiqueta y mensaje de error.
    name, label, value; type (text), options (lista), placeholder (opción vacía de la lista), class, id.
    attributes es HTML fijo escrito en la vista, nunca datos.
--}}
@php
    $id = $id ?? $name;
    $type = $type ?? 'text';
    $current = is_array($value ?? null) ? '' : ($value ?? '');
@endphp
<div class="field {{ $class ?? '' }}">
    <label for="{{ $id }}">{{ $label }}</label>
    @isset($options)
        <select id="{{ $id }}" name="{{ $name }}" {!! $attributes ?? '' !!}>
            @isset($placeholder)
                <option value="">{{ $placeholder }}</option>
            @endisset
            @foreach ($options as $optionValue => $text)
                <option value="{{ $optionValue }}" @if((string) $current === (string) $optionValue) selected @endif>{{ $text }}</option>
            @endforeach
        </select>
    @else
        <input id="{{ $id }}" name="{{ $name }}" type="{{ $type }}" value="{{ $current }}" {!! $attributes ?? '' !!}>
    @endisset
    @include('paginas.partials.field-error', ['field' => $name])
</div>
