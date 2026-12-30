@extends('layouts.app')

@section('contentApp')
<div class="container">
    <div class="row justify-content-center">
        <div class="col-md-10">
            <div class="card">
                <div class="card-header">{{ __('EDITAR ENCARGADO') }}</div>

                <div class="card-body">
                    @if (session('status'))
                        <div class="alert alert-success" role="alert">
                            {{ session('status') }}
                        </div>
                    @endif

                    @foreach ($encargado_muestra as $encargado)

                        <form method="POST" action="{{url('/')}}/encargado_muestra/{{$encargado['id_encargado']}}">

                            @method('PUT')
                            @csrf

                            <div class="row">

                                <div class="col-md-4">
                                    <label class="form-label">Nombre Completo</label>
                                    <input type="text" class="form-control" name="Nombre_completo" value="{{$encargado['Nombre_completo']}}" required>
                                </div>

                                <div class="col-md-4">
                                    <label class="form-label">Cargo</label>
                                    <select name="Cargo" class="form-control" required>
                                        <option value="">Seleccione uno...</option>
                                        @foreach ($Tipos_cargo as $cargo)
                                            <option value="{{ $cargo }}" @if($cargo == $encargado['Cargo']) selected @endif>{{ $cargo }}</option>
                                        @endforeach
                                    </select>
                                </div>

                                <div class="col-md-4">
                                    <label class="form-label">Género</label>
                                    <select name="Genero" class="form-control" required>
                                        <option value="">Seleccione uno...</option>
                                        @foreach ($Tipos as $genero)
                                            <option value="{{ $genero }}" @if($genero == $encargado['Genero']) selected @endif>{{ $genero }}</option>
                                        @endforeach
                                    </select>
                                </div>

                                <div class="col-md-4" style="margin-top:2%;">
                                    <label class="form-label">Correo Electrónico</label>
                                    <input type="email" class="form-control" name="Correo" value="{{$encargado['Correo']}}" required>
                                </div>

                                <div class="col-md-4" style="margin-top:2%;">
                                    <label class="form-label">Teléfono</label>
                                    <input type="text" class="form-control" name="Telefono" value="{{$encargado['Telefono']}}" required>
                                </div>

                                <div class="col-7" style="margin-top:4%;">
                                    <button type="submit" class="btn btn-primary">EDITAR</button>
                                    <a href="{{ url('/encargado_muestra') }}" class="btn btn-secondary">Cancelar</a>
                                </div>

                            </div>
                        </form>

                    @endforeach
                </div>
            </div>
        </div>
    </div>
</div>
@endsection
