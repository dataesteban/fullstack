<?php

namespace App\Http\Controllers\Api;

use App\Exports\ResultReport;
use App\Http\Requests\RecordRequest;
use App\Http\Requests\ResultPreviewRequest;
use App\Http\Requests\ResultRequest;
use App\Http\Requests\SearchRequest;
use App\Irca\Measurements;
use App\Irca\RiskLevel;
use App\parametroModel;
use App\Presenters\ResultPreview;
use App\Reports\ResultPdf;
use App\resultadoModel;
use App\Services\ResultFormBuilder;
use App\Services\ResultService;

class ResultController extends ApiController
{
    private $results;

    public function __construct(ResultService $results)
    {
        $this->results = $results;
    }

    public function index(SearchRequest $request)
    {
        $query = $this->applySearch($this->queryWithSample(), $request, [
            'muestra.documento', 'resultado.id_muestra', 'muestra.punto_muestreo', 'usuario_cliente.NombreCompleto',
        ]);

        return $this->respond($query->orderBy('resultado.id_resultado', 'desc')->get()->map(function ($result) {
            return $this->present($result);
        }));
    }

    public function show($id, RecordRequest $request)
    {
        $result = $this->queryWithSample()->where('resultado.id_resultado', $id)->firstOrFail();

        return $this->respond($this->presentWithAlerts($result));
    }

    public function store(ResultRequest $request)
    {
        $result = $this->results->create($request->validated(), $request->user()->id);

        return $this->respond($this->presentWithAlerts($result->fresh()), 201);
    }

    public function update($id, ResultRequest $request)
    {
        $result = resultadoModel::findOrFail($id);
        $this->results->update($result, $request->validated(), $request->user()->id);

        return $this->respond($this->presentWithAlerts($result->fresh()));
    }

    public function destroy($id, RecordRequest $request)
    {
        $this->results->delete(resultadoModel::findOrFail($id));

        return response()->json(null, 204);
    }

    /** Parámetros que el formulario de resultado debe pedir; los ve cualquier rol, como en la web. */
    public function formParameters()
    {
        return $this->respond(parametroModel::whereIn('nom_bd', Measurements::KEYS)->orderBy('id_parametro')->get([
            'id_parametro', 'Nom_parametro', 'nom_bd', 'Unidad_medida', 'metodo', 'minimo', 'maximo',
        ]));
    }

    /** IRCA y estado de cada valor mientras se digita; no guarda nada. */
    public function preview(ResultPreviewRequest $request, ResultFormBuilder $forms)
    {
        $form = $forms->buildPreviewByKey($request->only(Measurements::KEYS));

        return $this->respond(ResultPreview::present($form));
    }

    public function report($id, RecordRequest $request, ResultPdf $pdf)
    {
        return $pdf->buildDownload(resultadoModel::findOrFail($id));
    }

    public function export(ResultReport $report)
    {
        return $report->download();
    }

    private function queryWithSample()
    {
        return resultadoModel::leftJoin('muestra', 'resultado.id_muestra', '=', 'muestra.id_muestra')
            ->leftJoin('usuario_cliente', 'muestra.documento', '=', 'usuario_cliente.documento')
            ->select('resultado.*', 'muestra.documento', 'muestra.punto_muestreo', 'usuario_cliente.NombreCompleto');
    }

    /** Los resultados históricos se muestran "sin calcular" y sin veredicto. */
    private function present(resultadoModel $result): array
    {
        $data = $result->toArray();
        $isCalculated = $result->irca !== null;
        $data['irca'] = $isCalculated ? (float) $result->irca : null;
        $data['nivel_riesgo'] = $isCalculated ? $result->nivel_riesgo : RiskLevel::NOT_CALCULATED;
        $data['resultado'] = $isCalculated ? $result->resultado : RiskLevel::NOT_CALCULATED;

        return $data;
    }

    private function presentWithAlerts(resultadoModel $result): array
    {
        return $this->present($result) + ['alertas' => $this->results->findAlerts($result)];
    }
}
