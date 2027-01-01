<?php

namespace App\Http\Controllers\Api;

use App\Http\Requests\SupervisorRequest;
use App\Services\CatalogService;
use App\encargado_muestraModel;
use Illuminate\Database\Eloquent\Model;

/** Encargados de muestra. */
class SupervisorController extends CatalogController
{
    protected function newModel(): Model
    {
        return new encargado_muestraModel();
    }

    protected function requestClass(): string
    {
        return SupervisorRequest::class;
    }

    protected function service(): CatalogService
    {
        return app(CatalogService::class);
    }

    protected function searchColumns(): array
    {
        return ['Nombre_completo', 'Correo'];
    }
}
