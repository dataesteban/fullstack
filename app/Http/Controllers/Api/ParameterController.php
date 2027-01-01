<?php

namespace App\Http\Controllers\Api;

use App\Http\Requests\ParameterRequest;
use App\Services\CatalogService;
use App\Services\ParameterService;
use App\parametroModel;
use Illuminate\Database\Eloquent\Model;

class ParameterController extends CatalogController
{
    protected function newModel(): Model
    {
        return new parametroModel();
    }

    protected function requestClass(): string
    {
        return ParameterRequest::class;
    }

    protected function service(): CatalogService
    {
        return app(ParameterService::class);
    }

    protected function searchColumns(): array
    {
        return ['Nom_parametro', 'nom_bd', 'Unidad_medida'];
    }
}
