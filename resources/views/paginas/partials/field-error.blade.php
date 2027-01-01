@if ($errors->has($field))
    <p class="error" role="alert" data-error-for="{{ $field }}" v-pre><i class="i i-alert-outline" aria-hidden="true"></i><span>{{ $errors->first($field) }}</span></p>
@endif
