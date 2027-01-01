<?php

namespace App\Http\Controllers\Api;

use App\Http\Requests\RecordRequest;
use App\Http\Requests\SampleRequest;
use App\Http\Requests\SearchRequest;
use App\muestrasModel;
use App\Services\SampleService;
use App\Services\SampleSubmissionService;

class SampleController extends ApiController
{
    private $samples;

    public function __construct(SampleService $samples)
    {
        $this->samples = $samples;
    }

    public function index(SearchRequest $request)
    {
        $query = $this->applySearch($this->queryWithNames(), $request, [
            'muestra.documento', 'muestra.id_muestra', 'muestra.punto_muestreo', 'usuario_cliente.NombreCompleto',
        ]);

        return $this->respond($query->orderBy('muestra.id_muestra', 'desc')->get());
    }

    public function show($id, RecordRequest $request)
    {
        return $this->respond($this->queryWithNames()->where('muestra.id_muestra', $id)->firstOrFail());
    }

    public function store(SampleRequest $request, SampleSubmissionService $submissions)
    {
        $key = $request->header(SampleRequest::SUBMISSION_KEY_HEADER);
        $sample = $key === null
            ? $this->samples->save(new muestrasModel(), $request->validated())
            : $submissions->create($request->user()->id, $key, $request->validated());
        // Un reintento devuelve la que ya se había creado, con 200
        $status = $sample->wasRecentlyCreated ? 201 : 200;

        return $this->respond($sample->fresh(), $status);
    }

    public function update($id, SampleRequest $request)
    {
        $sample = muestrasModel::findOrFail($id);

        return $this->respond($this->samples->save($sample, $request->validated())->fresh());
    }

    public function destroy($id, RecordRequest $request)
    {
        $this->samples->delete(muestrasModel::findOrFail($id));

        return response()->json(null, 204);
    }

    private function queryWithNames()
    {
        return muestrasModel::leftJoin('departamentos', 'muestra.id_departamento', '=', 'departamentos.id_departamento')
            ->leftJoin('municipios', 'muestra.id_municipio', '=', 'municipios.id_municipio')
            ->leftJoin('usuario_cliente', 'muestra.documento', '=', 'usuario_cliente.documento')
            ->select('muestra.*', 'departamentos.DepNombre', 'municipios.CiuNombre', 'usuario_cliente.NombreCompleto');
    }
}
