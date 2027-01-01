<?php

namespace App\Services;

use App\muestrasModel;
use App\Presenters\ParameterReading;
use App\Presenters\RiskBadge;
use App\resultadoModel;
use App\User;
use App\usuario_clienteModel;

/** Reúne lo que muestran el detalle de un resultado y su informe PDF. */
class ResultSheetBuilder
{
    private $catalog;
    private $results;

    public function __construct(ParameterCatalog $catalog, ResultService $results)
    {
        $this->catalog = $catalog;
        $this->results = $results;
    }

    /** @return array{sample: ?muestrasModel, client: ?usuario_clienteModel} */
    public function buildSample(int $sampleId): array
    {
        $sample = muestrasModel::leftJoin('departamentos', 'muestra.id_departamento', '=', 'departamentos.id_departamento')
            ->leftJoin('municipios', 'muestra.id_municipio', '=', 'municipios.id_municipio')
            ->select('muestra.*', 'departamentos.DepNombre', 'municipios.CiuNombre')
            ->where('muestra.id_muestra', $sampleId)
            ->first();
        $client = $sample === null ? null : usuario_clienteModel::where('documento', $sample->documento)->first();

        return ['sample' => $sample, 'client' => $client];
    }

    public function buildResult(resultadoModel $result): array
    {
        $readings = $this->catalog->findMeasuredParameters()->map(function ($parameter) use ($result) {
            return new ParameterReading($parameter, $result->getAttribute($parameter->nom_bd));
        });

        return [
            'result' => $result,
            'isCalculated' => $result->irca !== null,
            'badge' => RiskBadge::describe($result),
            'readings' => $readings,
            'alerts' => $this->results->findAlerts($result),
            'signer' => User::where('id', $result->id_encargado)->value('name') ?? 'Sin encargado',
        ];
    }
}
