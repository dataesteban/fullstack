<?php

namespace App\Http\Controllers;

use App\Presenters\Notice;
use App\Http\Requests\ParameterRequest;
use App\Http\Requests\RecordRequest;
use App\Http\Requests\WebSearchRequest;
use App\parametroModel;
use App\Presenters\Format;
use App\Presenters\ParameterReading;
use App\Services\ParameterService;

class parametroController extends Controller
{
    public function index()
    {
        return view('paginas.v_parametro');
    }

    public function show($id_parametro)
    {
        return view('paginas.editarParametro', ['record' => parametroModel::findOrFail($id_parametro)]);
    }

    public function store(ParameterRequest $request, ParameterService $parameters)
    {
        $parameters->save(new parametroModel(), $request->validated());

        return $this->finish('/parametro', Notice::SAVED);
    }

    public function update($id_parametro, ParameterRequest $request, ParameterService $parameters)
    {
        $parameters->save(parametroModel::findOrFail($id_parametro), $request->validated());

        return $this->finish('/parametro', Notice::SAVED);
    }

    public function destroy($id_parametro, RecordRequest $request, ParameterService $parameters)
    {
        $parameters->delete(parametroModel::findOrFail($id_parametro));

        return response()->json(['success' => true]);
    }

    public function buscarParametro($textoParametro, WebSearchRequest $request)
    {
        $parameters = $textoParametro === '-'
            ? parametroModel::all()
            : parametroModel::where('id_parametro', 'LIKE', '%' . $textoParametro . '%')->get();

        return $parameters->map(function (parametroModel $parameter) {
            $reading = new ParameterReading($parameter);

            return $parameter->toArray() + [
                'limite' => $reading->describeLimit(),
                'puntaje' => $reading->getScore() === null ? 'Sin puntaje' : Format::number($reading->getScore()),
            ];
        });
    }
}
