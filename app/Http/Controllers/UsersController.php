<?php

namespace App\Http\Controllers;

use App\Presenters\Notice;
use App\Http\Requests\RecordRequest;
use App\Http\Requests\UserRequest;
use App\Http\Requests\WebSearchRequest;
use App\Services\UserService;
use App\User;
use App\usersModel;

class usersController extends Controller
{
    private const ROLE_NAMES = ['Administrador', 'Admin. secundario', 'Administrativo'];

    public function index()
    {
        return view('paginas.v_users');
    }

    public function show($id)
    {
        $user = usersModel::findOrFail($id);
        if (! $this->canManage($user)) {
            return redirect('/users')->with('error', 'No tiene permiso para editar al Administrador.');
        }

        return view('paginas.editarUsers', ['record' => $user]);
    }

    public function store(UserRequest $request, UserService $users)
    {
        $users->save(new User(), $request->validated());

        return $this->finish('/users', Notice::SAVED);
    }

    public function update($id, UserRequest $request, UserService $users)
    {
        $users->save(User::findOrFail($id), $request->validated());

        return $this->finish('/users', Notice::SAVED);
    }

    public function deshabilitar($id, RecordRequest $request, UserService $users)
    {
        $user = User::findOrFail($id);
        $users->changeStatus($request->user(), $user, (int) $user->estado === 1 ? 0 : 1);

        return response()->json(['success' => true]);
    }

    public function destroy($id, RecordRequest $request, UserService $users)
    {
        $users->delete($request->user(), User::findOrFail($id));

        return response()->json(['success' => true]);
    }

    public function buscarUsers($textoUsers, WebSearchRequest $request)
    {
        $users = $textoUsers === '-'
            ? usersModel::all()
            : usersModel::where('id', 'LIKE', '%' . $textoUsers . '%')->get();

        return $users->map(function (usersModel $user) {
            return $user->toArray() + [
                'rol' => self::ROLE_NAMES[$user->Tipo_usuario] ?? 'Sin rol',
                'estado_nombre' => (int) $user->estado === 1 ? 'Deshabilitado' : 'Activo',
                // Solo deciden qué botones se ven; el permiso lo valida cada acción
                'puede_gestionar' => $this->canManage($user),
                'es_propio' => (int) $user->id === (int) auth()->id(),
            ];
        });
    }

    /** El Admin. secundario no modifica administradores. */
    private function canManage(usersModel $user): bool
    {
        return (int) auth()->user()->Tipo_usuario === 0 || (int) $user->Tipo_usuario !== 0;
    }
}
