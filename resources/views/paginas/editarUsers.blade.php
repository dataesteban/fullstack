@extends('layouts.app')

@section('contentApp')
<div class="container">
    <div class="row justify-content-center">
        <div class="col-md-10">
            <div class="card">
                <div class="card-header">{{ __('EDITAR LOS USUARIOS DEL SISTEMA') }}</div>

                <div class="card-body">
                    @if (session('status'))
                        <div class="alert alert-success" role="alert">
                            {{ session('status') }}
                        </div>
                    @endif

             

                    @foreach ($users as $vari)
                   

                            <form method="POST" action="{{url('/')}}/users/{{$vari['id']}}">
                            @method('PUT')

                            @csrf
<div class="row">
  <div class="col-md-4">
    <label class="form-label">Nombre Completo</label>
    <input type="text" class="form-control" name="name" value="{{$vari['name']}}" required>
  </div>

  <div class="col-md-4">
    <label class="form-label">Correo Electronico</label>
    <input type="email" class="form-control" name="email" value="{{$vari['email']}}" required>
  </div>

  <div class="col-md-4">
    <label class="form-label">Contraseña</label>
    <input type="password" class="form-control" name="contrasena" placeholder="Si deseas cambiar ingresa la contraseña">
  </div>

  @if(auth()->user()->Tipo_usuario == 0)
  <div class="col-md-4" style="margin-top:2%;">
    <label class="form-label">Rol</label>
    <select name="Tipo_usuario" class="form-control" required>
      <option value="0" @if($vari['Tipo_usuario'] == 0) selected @endif>Admin</option>
      <option value="1" @if($vari['Tipo_usuario'] == 1) selected @endif>AdminSecundario</option>
      <option value="2" @if($vari['Tipo_usuario'] == 2) selected @endif>Administrativo</option>
    </select>
  </div>
  @else
    <input type="hidden" name="Tipo_usuario" value="{{$vari['Tipo_usuario']}}">
  @endif

 
  <div class="col-7" style="margin-top:4%;">
    <button type="submit" class="btn btn-primary">EDITAR</button>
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
