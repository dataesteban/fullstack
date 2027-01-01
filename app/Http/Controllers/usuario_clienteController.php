<?php

namespace App\Http\Controllers;

use App\Presenters\Notice;
use App\Http\Requests\ClientRequest;
use App\Http\Requests\RecordRequest;
use App\Http\Requests\WebSearchRequest;
use App\Services\ClientService;
use App\usuario_clienteModel;

class usuario_clienteController extends Controller
{
    public function index()
    {
        return view('paginas.v_usuario_cliente');
    }

    public function show($idCliente)
    {
        return view('paginas.editarUsuario_cliente', ['record' => usuario_clienteModel::findOrFail($idCliente)]);
    }

    public function store(ClientRequest $request, ClientService $clients)
    {
        $clients->save(new usuario_clienteModel(), $request->validated());

        return $this->finish('/usuario_cliente', Notice::SAVED);
    }

    public function update($idCliente, ClientRequest $request, ClientService $clients)
    {
        $clients->save(usuario_clienteModel::findOrFail($idCliente), $request->validated());

        return $this->finish('/usuario_cliente', Notice::SAVED);
    }

    public function destroy($idCliente, RecordRequest $request, ClientService $clients)
    {
        $clients->delete(usuario_clienteModel::findOrFail($idCliente));

        return response()->json(['success' => true]);
    }

    public function buscarPorDocumento($documento)
    {
        $client = usuario_clienteModel::where('documento', $documento)->first();

        return response()->json(['NombreCompleto' => $client->NombreCompleto ?? '']);
    }

    public function buscarUsuario($textoUsuario, WebSearchRequest $request)
    {
        if (! $request->ajax()) {
            return null;
        }
        if ($textoUsuario === '-') {
            return usuario_clienteModel::orderBy('idCliente', 'DESC')->get();
        }

        return usuario_clienteModel::where('documento', 'LIKE', '%' . $textoUsuario . '%')->get();
    }
}
