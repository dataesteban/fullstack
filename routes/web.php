<?php

use Illuminate\Support\Facades\Route;
use Illuminate\Support\Facades\Auth;

/*
|--------------------------------------------------------------------------
| Web Routes
|--------------------------------------------------------------------------
|
| Roles: 0 = Administrador, 1 = Admin. secundario, 2 = Administrativo.
| Solo la portada y el inicio de sesión son públicos.
|
*/

// La portada es el ingreso; con sesión lleva al tablero
Route::view('/', 'auth.login')->middleware('guest');

// El registro público está cerrado: las cuentas las crea un administrador
// Sin recuperación por correo: la contraseña la cambia un administrador desde Usuarios
Auth::routes(['register' => false, 'reset' => false, 'confirm' => false]);

Route::middleware('auth')->group(function () {

    // Solo administradores
    Route::middleware('rol:0,1')->group(function () {
        Route::resource('/tomaMuestras', 'muestrasController')->only(['store', 'destroy']);
        Route::get('/tomaMuestraAgregar', 'muestrasController@create');

        Route::resource('/encargado_muestra', 'encargado_muestraController')->except(['create', 'edit']);
        Route::view('/registrarEncargado_muestra', 'paginas.registrarEncargado_muestra');
        Route::get('/encargado_muestraBuscar/{cadena}', 'encargado_muestraController@buscarEncargado');

        Route::view('/registrarUsuario_cliente', 'paginas.registrarUsuario_cliente');
        Route::resource('/usuario_cliente', 'usuario_clienteController')->except(['create', 'edit']);
        Route::get('/usuario_clienteBuscar/{cadena}', 'usuario_clienteController@buscarUsuario');

        Route::resource('/parametro', 'parametroController')->except(['create', 'edit']);
        Route::view('/registrarParametro', 'paginas.registrarParametro');
        Route::get('/parametroBuscar/{cadena}', 'parametroController@buscarParametro');

        Route::post('/register', 'UsersController@store')->name('register');
        Route::post('/desactivar/{id}', 'UsersController@deshabilitar');
        Route::resource('/users', 'usersController')->except(['create', 'edit']);
        Route::view('/registrarUsers', 'paginas.registrarUsers');
        Route::get('/usersBuscar/{cadena}', 'usersController@buscarUsers');
    });

    // Cualquier usuario con sesión
    Route::get('/home', 'HomeController@index')->name('home');

    Route::resource('/tomaMuestras', 'muestrasController')->only(['index', 'show', 'update']);
    Route::get('/vistaTomaMuestras/{id_muestra}', 'muestrasController@verMas');
    Route::get('/buscarMuestra/{textoMuestra}', 'muestrasController@buscarMuestra');
    Route::get('/clientePorDocumento/{documento}', 'usuario_clienteController@buscarPorDocumento');

    Route::get('/municipios/{id_departamento}', 'MunicipioController@consultarMunicipios');
    Route::resource('/departamento', 'DepartamentoController')->only(['index']);

    Route::get('/registro_resultado_muestra/{id_muestra}', 'resultController@v_registro_resultado_muestra');
    Route::post('/v_resultadoStore', 'resultadoController@store');
    Route::post('/resultadoUpdate/{id_resultado}', 'resultadoController@update');
    Route::get('/consultarResultado/{id_muestra}', 'resultController@consultar_muestra_en_resultado');
    Route::post('/resultado/vista-previa', 'resultadoController@preview');
    Route::get('/resultado/{id}/informe', 'resultadoController@report');
    Route::resource('/resultado', 'resultadoController')->only(['index', 'show', 'store', 'update', 'destroy']);
    Route::get('/resultadoVerMas/{id_resultado}', 'resultadoController@verMas');
    Route::view('/registrarResultado', 'paginas.registrarResultado');
    Route::get('/resultadoBuscar/{cadena}', 'resultadoController@buscarResultado');
    Route::get('/resultado-list-excel', 'resultadoController@exportExcel')->name('resultado.excel');

    Route::get('/contactoForm/{id}', 'contactoController@index')->name('contact');
    Route::post('sendbasicemail', 'MailController@basic_email');
});
