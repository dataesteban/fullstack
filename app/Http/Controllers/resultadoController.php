<?php

namespace App\Http\Controllers;

use App\Presenters\Notice;
use App\Exports\ResultReport;
use App\Http\Requests\RecordRequest;
use App\Http\Requests\ResultPreviewRequest;
use App\Http\Requests\WebResultRequest;
use App\Http\Requests\WebSearchRequest;
use App\Presenters\ParameterReading;
use App\Presenters\RiskBadge;
use App\Reports\ResultPdf;
use App\resultadoModel;
use App\Services\ResultFormBuilder;
use App\Services\ResultService;
use App\Services\ResultSheetBuilder;

class resultadoController extends Controller
{
    public function exportExcel(ResultReport $report)
    {
        return $report->download();
    }

    public function index()
    {
        return view('paginas.v_resultado');
    }

    /** Cada resultado se edita por su propio id: una muestra puede tener varios. */
    public function show($id_resultado, ResultFormBuilder $forms, ResultSheetBuilder $sheets)
    {
        $result = resultadoModel::findOrFail($id_resultado);
        $form = $forms->build(function ($parameter) use ($result) {
            return old($parameter->id_parametro, $result->getAttribute($parameter->nom_bd));
        });

        return view('paginas.editarResultado', $form + $sheets->buildSample((int) $result->id_muestra) + [
            'resultado' => $result,
        ]);
    }

    /** Todos los resultados de una muestra, el más reciente primero. */
    public function verMas($id_muestra, RecordRequest $request, ResultSheetBuilder $sheets)
    {
        $results = resultadoModel::where('id_muestra', $id_muestra)->orderBy('id_resultado', 'desc')->get();
        $data = $sheets->buildSample((int) $id_muestra);
        abort_if($results->isEmpty() || $data['sample'] === null, 404);

        return view('paginas.resultadoVerMas', $data + [
            'sheets' => $results->map(function (resultadoModel $result) use ($sheets) {
                return $sheets->buildResult($result);
            }),
        ]);
    }

    /** IRCA de lo que se está digitando, calculado por el mismo servicio que lo guarda. */
    public function preview(ResultPreviewRequest $request, ResultFormBuilder $forms)
    {
        $form = $forms->buildPreview(function ($parameter) use ($request) {
            return $request->input($parameter->id_parametro);
        });
        if ($form['problem'] !== null) {
            return response()->json(['error' => $form['problem']], 409);
        }
        $evaluation = $form['evaluation'];

        return response()->json([
            'irca' => $evaluation ? $evaluation->getIrca() : null,
            'nivel' => $evaluation ? $evaluation->getRiskLevel() : null,
            'veredicto' => $evaluation ? $evaluation->getVerdict() : null,
            'resumen' => view('paginas.partials.live-irca', $form)->render(),
            'filas' => $form['readings']->values()->mapWithKeys(function (ParameterReading $reading) {
                return [$reading->getId() => [
                    'estado' => $reading->getState(),
                    'escala' => view('paginas.partials.gauge', ['reading' => $reading])->render(),
                    'cumple' => view('paginas.partials.compliance', [
                        'state' => $reading->getState(), 'correction' => $reading->describeProblem(),
                    ])->render(),
                ]];
            }),
        ]);
    }

    public function report($id_resultado, RecordRequest $request, ResultPdf $pdf)
    {
        return $pdf->buildDownload(resultadoModel::findOrFail($id_resultado));
    }

    public function update($id_resultado, WebResultRequest $request, ResultService $results)
    {
        $result = resultadoModel::findOrFail($id_resultado);
        $results->update($result, $request->validated(), $request->user()->id);

        return $this->finish('/resultado', Notice::SAVED);
    }

    public function store(WebResultRequest $request, ResultService $results)
    {
        $results->create($request->validated(), $request->user()->id);

        return $this->finish('/resultado', Notice::SAVED);
    }

    public function destroy($id_resultado, RecordRequest $request, ResultService $results)
    {
        $results->delete(resultadoModel::findOrFail($id_resultado));

        return response()->json(['success' => true]);
    }

    public function buscarResultado($textoResultado, WebSearchRequest $request)
    {
        $query = resultadoModel::join('muestra', 'resultado.id_muestra', '=', 'muestra.id_muestra')
            ->leftJoin('usuario_cliente', 'muestra.documento', '=', 'usuario_cliente.documento')
            ->select(
                'resultado.id_resultado',
                'resultado.id_muestra',
                'resultado.fecha_resultado',
                'resultado.irca',
                'resultado.nivel_riesgo',
                'muestra.punto_muestreo',
                'muestra.documento',
                'usuario_cliente.NombreCompleto'
            )
            ->orderBy('resultado.id_resultado', 'desc');
        if ($textoResultado !== '-') {
            $query->where('muestra.documento', 'like', '%' . addcslashes($textoResultado, '%_\\') . '%');
        }

        return $query->get()->map(function (resultadoModel $result) {
            return $result->toArray() + ['nivel' => RiskBadge::describe($result)];
        });
    }
}
