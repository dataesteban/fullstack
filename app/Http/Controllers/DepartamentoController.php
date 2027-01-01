<?php

namespace App\Http\Controllers;

use Illuminate\Http\Request;

use App\DepartamentoModel;

class DepartamentoController extends Controller
{
    public function index(Request $request){

        $departamentos = DepartamentoModel::all();

        if($request->ajax()){

            foreach($departamentos as $departamento)

            $departamentosArray[$departamento->id_departamento] = $departamento->DepNombre;
        

        return response()->json($departamentosArray);

        }else if($request->isMethod('post')){

        return view("paginas.departamento", array("departamentos"=>$departamentos));
    }
}
}
