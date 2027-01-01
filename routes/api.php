<?php

use Illuminate\Support\Facades\Route;

/*
|--------------------------------------------------------------------------
| API
|--------------------------------------------------------------------------
|
| Misma matriz de roles que routes/web.php:
| 0 = Administrador, 1 = Admin. secundario, 2 = Administrativo.
| Contrato en docs/api.md.
|
*/

Route::namespace('Api')->group(function () {
    Route::post('/sesion', 'SessionController@login');

    // El cupo va antes que el token, para limitar por IP también a quien no lo trae. Es propio:
    // escribir en el formulario no gasta el de las demás solicitudes
    Route::post('/resultados/vista-previa', 'ResultController@preview')
        ->middleware(['throttle:120,1,preview', 'api.token'])
        ->withoutMiddleware('throttle:60,1');

    Route::middleware('api.token')->group(function () {
        // Solo administradores
        Route::middleware('rol:0,1')->group(function () {
            Route::post('/muestras', 'SampleController@store');
            Route::delete('/muestras/{id}', 'SampleController@destroy');

            Route::apiResource('clientes', 'ClientController')->parameters(['clientes' => 'id']);
            Route::apiResource('encargados', 'SupervisorController')->parameters(['encargados' => 'id']);
            Route::apiResource('parametros', 'ParameterController')->parameters(['parametros' => 'id']);
            Route::apiResource('usuarios', 'UserController')->parameters(['usuarios' => 'id']);
            Route::patch('/usuarios/{id}/estado', 'UserController@changeStatus');
        });

        // Cualquier usuario con sesión
        // Cerrar sesión no depende del cupo: el token debe poder revocarse siempre
        Route::delete('/sesion', 'SessionController@logout')->withoutMiddleware('throttle:60,1');
        Route::get('/perfil', 'SessionController@profile');

        Route::get('/muestras', 'SampleController@index');
        Route::get('/muestras/{id}', 'SampleController@show');
        Route::put('/muestras/{id}', 'SampleController@update');
        Route::get('/clientes/documento/{document}', 'ClientController@findByDocument');

        Route::get('/resultados/parametros', 'ResultController@formParameters');
        Route::get('/resultados/excel', 'ResultController@export');
        Route::get('/resultados/{id}/informe', 'ResultController@report');
        Route::apiResource('resultados', 'ResultController')->parameters(['resultados' => 'id']);

        Route::get('/departamentos', 'LocationController@departments');
        Route::get('/departamentos/{departmentId}/municipios', 'LocationController@municipalities');
    });
});
