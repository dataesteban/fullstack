<?php

namespace App\Http\Controllers\Api;

use App\DepartamentoModel;
use App\Http\Requests\SearchRequest;
use App\MunicipioModel;

class LocationController extends ApiController
{
    public function departments(SearchRequest $request)
    {
        $query = $this->applySearch(DepartamentoModel::query(), $request, ['DepNombre']);

        return $this->respond($query->orderBy('DepNombre')->get(['id_departamento', 'DepNombre']));
    }

    public function municipalities($departmentId, SearchRequest $request)
    {
        $query = $this->applySearch(
            MunicipioModel::where('id_departamento', $departmentId),
            $request,
            ['CiuNombre']
        );

        return $this->respond($query->orderBy('CiuNombre')->get(['id_municipio', 'CiuNombre', 'id_departamento']));
    }
}
