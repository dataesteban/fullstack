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

Route::get('/', function () {
    return view('welcome');
});

// El registro público está cerrado: las cuentas las crea un administrador
Auth::routes(['register' => false]);

Route::middleware('auth')->group(function () {

    // Solo administradores
    Route::middleware('rol:0,1')->group(function () {
        Route::resource('/tomaMuestras', 'muestrasController')->only(['create', 'store', 'destroy']);
        Route::view('/tomaMuestraAgregar', 'paginas.tomaMuestraAgregar');

        Route::resource('/encargado_muestra', 'encargado_muestraController');
        Route::view('/registrarEncargado_muestra', 'paginas.registrarEncargado_muestra');
        Route::get('/encargado_muestraBuscar/{cadena}', 'encargado_muestraController@buscarEncargado');

        Route::view('/registrarUsuario_cliente', 'paginas.registrarUsuario_cliente');
        Route::resource('/usuario_cliente', 'usuario_clienteController');
        Route::get('/usuario_clienteBuscar/{cadena}', 'usuario_clienteController@buscarUsuario');

        Route::resource('/parametro', 'parametroController');
        Route::view('/registrarParametro', 'paginas.registrarParametro');
        Route::get('/parametroBuscar/{cadena}', 'parametroController@buscarParametro');

        Route::post('/register', 'UsersController@store')->name('register');
        Route::post('/desactivar/{id}', 'UsersController@deshabilitar');
        Route::resource('/users', 'usersController');
        Route::view('/registrarUsers', 'paginas.registrarUsers');
        Route::get('/usersBuscar/{cadena}', 'usersController@buscarUsers');
    });

    // Cualquier usuario con sesión
    Route::get('/home', 'HomeController@index')->name('home');

    Route::resource('/tomaMuestras', 'muestrasController')->except(['create', 'store', 'destroy']);
    Route::get('/vistaTomaMuestras/{id_muestra}', 'muestrasController@verMas');
    Route::get('/buscarMuestra/{textoMuestra}', 'muestrasController@buscarMuestra');
    Route::get('/clientePorDocumento/{documento}', 'usuario_clienteController@buscarPorDocumento');

    Route::resource('/Vista_Municipios', 'MunicipioController')->only(['index', 'show']);
    Route::get('/municipios/{id_departamento}', 'MunicipioController@consultarMunicipios');
    Route::resource('/departamento', 'DepartamentoController')->only(['index', 'show']);
    Route::get('/departamentoShow/{id}', 'DepartamentoController@show');

    Route::get('/registro_resultado_muestra/{id_muestra}', 'resultController@v_registro_resultado_muestra');
    Route::post('/v_resultadoStore', 'resultadoController@store');
    Route::post('/resultadoUpdate/{id_resultado}', 'resultadoController@update');
    Route::resource('/resultado', 'resultController');
    Route::get('/consultarResultado/{id_muestra}', 'resultController@consultar_muestra_en_resultado');
    Route::resource('/resultado', 'resultadoController');
    Route::get('/resultadoVerMas/{id_resultado}', 'resultadoController@verMas');
    Route::view('/registrarResultado', 'paginas.registrarResultado');
    Route::get('/resultadoBuscar', 'resultadoController@buscarResultado');
    Route::get('/resultadoBuscar/{cadena}', 'resultadoController@buscarResultado');
    Route::get('/resultado-list-excel', 'resultadoController@exportExcel')->name('resultado.excel');

    Route::get('/contactoForm/{id}', 'contactoController@index')->name('contact');
    Route::post('sendbasicemail', 'MailController@basic_email');
});
