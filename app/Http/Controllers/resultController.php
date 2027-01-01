<?php

namespace App\Http\Controllers;

use App\resultModel;
use App\Services\ResultFormBuilder;
use App\Services\ResultSheetBuilder;

class resultController extends Controller
{
    public function v_registro_resultado_muestra($id_muestra, ResultFormBuilder $forms, ResultSheetBuilder $sheets)
    {
        $form = $forms->build(function ($parameter) {
            return old($parameter->id_parametro);
        });

        $data = $sheets->buildSample((int) $id_muestra);
        abort_if($data['sample'] === null, 404);

        return view('paginas.registro_resultado_muestra', $form + $data + [
            'id_muestra' => $id_muestra,
        ]);
    }

    /** Cuántos resultados tiene una muestra. */
    public function consultar_muestra_en_resultado($id_muestra)
    {
        return resultModel::where('id_muestra', $id_muestra)->count();
    }
}
