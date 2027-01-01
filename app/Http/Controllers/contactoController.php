<?php

namespace App\Http\Controllers;

use App\resultadoModel;
use App\Services\ResultSheetBuilder;

/** Formulario de correo en página propia; el detalle del resultado usa el mismo en una ventana. */
class contactoController extends Controller
{
    public function index($id, ResultSheetBuilder $sheets)
    {
        $data = $sheets->buildSample((int) $id);
        abort_if($data['sample'] === null, 404);

        return view('paginas.contact', $data + [
            'sampleId' => (int) $id,
            'resultId' => resultadoModel::where('id_muestra', $id)->max('id_resultado'),
        ]);
    }
}
