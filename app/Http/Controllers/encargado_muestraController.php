<?php

namespace App\Http\Controllers;

use App\Presenters\Notice;
use App\encargado_muestraModel;
use App\Http\Requests\RecordRequest;
use App\Http\Requests\SupervisorRequest;
use App\Http\Requests\WebSearchRequest;
use App\Services\CatalogService;

class encargado_muestraController extends Controller
{
    public function index()
    {
        return view('paginas.encargado_muestra_vista');
    }

    public function show($id_encargado)
    {
        return view('paginas.editarEncargado_muestra', [
            'record' => encargado_muestraModel::findOrFail($id_encargado),
        ]);
    }

    public function store(SupervisorRequest $request, CatalogService $supervisors)
    {
        $supervisors->save(new encargado_muestraModel(), $request->validated());

        return $this->finish('/encargado_muestra', Notice::SAVED);
    }

    public function update($id_encargado, SupervisorRequest $request, CatalogService $supervisors)
    {
        $supervisors->save(encargado_muestraModel::findOrFail($id_encargado), $request->validated());

        return $this->finish('/encargado_muestra', Notice::SAVED);
    }

    public function destroy($id_encargado, RecordRequest $request, CatalogService $supervisors)
    {
        $supervisors->delete(encargado_muestraModel::findOrFail($id_encargado));

        return response()->json(['success' => true]);
    }

    public function buscarEncargado($textoEncargado, WebSearchRequest $request)
    {
        if ($textoEncargado === '-') {
            return encargado_muestraModel::all();
        }

        return encargado_muestraModel::where('Nombre_completo', 'LIKE', '%' . $textoEncargado . '%')->get();
    }
}
