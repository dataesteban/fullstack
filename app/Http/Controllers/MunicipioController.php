<?php

namespace App\Http\Controllers;

use Illuminate\Http\Request;

use App\MunicipioModel;

class MunicipioController extends Controller
{
    public function consultarMunicipios(Request $request){

        $municipiosArray = MunicipioModel::where('id_departamento', $request->id_departamento)
            ->pluck('CiuNombre', 'id_municipio')->all();

        return response()->json($municipiosArray ?: ['' => 'VACÍO']);
    }
}
