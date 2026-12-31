<?php

namespace App\Http\Controllers;

use Illuminate\Http\Request;
use Illuminate\Support\Facades\Hash;
use App\usersModel;

class usersController extends Controller
{
    public function index(){
        if (auth()->user()->Tipo_usuario != 0 && auth()->user()->Tipo_usuario != 1) {
            return redirect('/home');
        }
        $users = usersModel::all();
        return view("paginas.v_users", array("users"=>$users));
    }

    public function show($id){

        $users = usersModel::where("id", $id)->get();

        if(count($users)!=0){

            if ($users[0]['Tipo_usuario'] == 0 && auth()->user()->Tipo_usuario != 0) {
                return redirect('/users')->with('error', 'No tienes acceso para editar al Administrador.');
            }

            $Tipo_usuario = array(
                "Admin", "AdminSecundario"
            );

            return view("paginas.editarUsers", array(

                "users"    =>  $users,
                "usuario"    => $Tipo_usuario

            ));
            

        }else{

            return view("paginas.editarUsers", array("estatus"=>404));
        }

    }

    public function update($id, Request $request){
        $this->autorizarCambioDeAdministrador($request->input("Tipo_usuario"), $id);

        $datos = array(
            "name"          => $request->input("name"),
            "email"         => $request->input("email"),
            "Tipo_usuario"  => $request->input("Tipo_usuario"),
        );

        if ($request->input("contrasena")) {
            $datos["password"] = Hash::make($request->input("contrasena"));
        }

        if(!empty($datos)){
            $users = usersModel::where('id', $id)->update($datos);
            return redirect("/users");
        }
    }
    public function deshabilitar($id){
        $users = usersModel::where("id", $id)->get();
        if (count($users) == 0) {
            return response()->json(["error" => "Usuario no encontrado."], 404);
        }
        if (auth()->id() == $id) {
            return response()->json(["error" => "No puedes deshabilitar tu propia cuenta."], 403);
        }
        if ($users[0]['Tipo_usuario'] == 0 && auth()->user()->Tipo_usuario != 0) {
            return response()->json(["error" => "No tienes acceso para deshabilitar al Administrador."], 403);
        }
        $estado = $users[0]['estado'];
        if ($estado == 1){
            usersModel::where('id', $id)->update(["estado" => 0]);
        }else{
            usersModel::where('id', $id)->update(["estado" => 1]);
        }
        return response()->json(["success" => true]);
    }

    public function store(Request $request){
        $this->autorizarCambioDeAdministrador($request->input("Tipo_usuario"));

        $datos = array(
            
            "name"              => $request->input("name"),
            "email"             => $request->input("email"),
            "password"             => Hash::make($request->input("password")),
            "Tipo_usuario"      => $request->input("Tipo_usuario")
        );

        if(!empty($datos)){
            $users = usersModel::insert($datos);
            return redirect("/users");
        }
    }

    private function autorizarCambioDeAdministrador($tipoSolicitado, $id = null)
    {
        if ((int) auth()->user()->Tipo_usuario === 0) {
            return;
        }
        $esAdministrador = $id !== null
            && usersModel::where("id", $id)->where("Tipo_usuario", 0)->exists();

        abort_if($esAdministrador || (string) $tipoSolicitado === "0", 403);
    }

    public function destroy($id){
        $users = usersModel::where("id", $id)->get();
        if (count($users) == 0) {
            return response()->json(["error" => "Usuario no encontrado."], 404);
        }
        if ($users[0]['Tipo_usuario'] == 0 && auth()->user()->Tipo_usuario != 0) {
            return response()->json(["error" => "No tienes acceso para eliminar al Administrador."], 403);
        }
        return usersModel::where('id', $id)->delete();
    }

    public function buscarUsers($textoUsers, Request $request){

        if($textoUsers === '-'){
            $users = usersModel::all();
            
            return $users;
        }else{

            $users=usersModel::where('id', 'LIKE', '%'.$textoUsers.'%')->get();

            return $users;
        }

       

    }
}
