<?php

namespace App\Http\Controllers;

use App\Presenters\Notice;
use App\DepartamentoModel;
use App\Http\Requests\RecordRequest;
use App\Http\Requests\SampleRequest;
use App\Http\Requests\WebSearchRequest;
use App\MunicipioModel;
use App\muestrasModel;
use App\resultadoModel;
use App\Services\ResultSheetBuilder;
use App\Services\SampleOverview;
use App\Services\SampleService;
use App\usuario_clienteModel;

class muestrasController extends Controller
{
    public function index()
    {
        return view('paginas.tomaMuestras');
    }

    public function create()
    {
        return view('paginas.tomaMuestraAgregar', $this->loadLocations() + [
            'client' => $this->findClient(old('documento')),
        ]);
    }

    public function verMas($id_muestra, RecordRequest $request, ResultSheetBuilder $sheets)
    {
        $data = $sheets->buildSample((int) $id_muestra);
        abort_if($data['sample'] === null, 404);

        return view('paginas.vistaTomaMuestras', $data + [
            'hasResult' => resultadoModel::where('id_muestra', $id_muestra)->exists(),
        ]);
    }

    public function show($id_muestra)
    {
        $sample = muestrasModel::findOrFail($id_muestra);
        return view('paginas.editarTomaMuestra', $this->loadLocations() + [
            'sample' => $sample,
            'client' => $this->findClient(old('documento', $sample->documento)),
        ]);
    }

    public function store(SampleRequest $request, SampleService $samples)
    {
        $sample = $samples->save(new muestrasModel(), $request->validated());

        return $this->finish('/tomaMuestras', Notice::SAVED);
    }

    public function update($id_muestra, SampleRequest $request, SampleService $samples)
    {
        $samples->save(muestrasModel::findOrFail($id_muestra), $request->validated());

        return $this->finish('/tomaMuestras', Notice::SAVED);
    }

    public function destroy($id_muestra, RecordRequest $request, SampleService $samples)
    {
        $samples->delete(muestrasModel::findOrFail($id_muestra));

        return response()->json(['success' => true]);
    }

    public function buscarMuestra($textoMuestra, WebSearchRequest $request, SampleOverview $overview)
    {
        if (! $request->ajax()) {
            return null;
        }

        return $overview->findAll($textoMuestra === '-' ? null : $textoMuestra);
    }

    private function findClient($document): ?usuario_clienteModel
    {
        return usuario_clienteModel::where('documento', (int) $document)->first();
    }

    private function loadLocations(): array
    {
        return [
            'departments' => DepartamentoModel::orderBy('DepNombre')->get(),
            'municipalities' => MunicipioModel::orderBy('CiuNombre')
                ->get(['id_municipio', 'id_departamento', 'CiuNombre']),
        ];
    }
}
