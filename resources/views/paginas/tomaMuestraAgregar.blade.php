@extends('layouts.app')

@section('contentApp')
<div class="page">
    <div class="page-head">
        <div class="title">
            <a class="btn icon" href="{{ url('/tomaMuestras') }}" aria-label="Volver"><i class="i i-arrow-left" aria-hidden="true"></i></a>
            <h1>Registrar muestra</h1>
        </div>
    </div>
    @include('paginas.partials.sample-form', ['action' => url('/tomaMuestras'), 'sample' => null])
</div>
@endsection
