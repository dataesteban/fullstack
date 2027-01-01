<?php

namespace App\Http\Controllers\Api;

use App\Http\Requests\ClientRequest;
use App\Http\Requests\RecordRequest;
use App\Services\CatalogService;
use App\Services\ClientService;
use App\usuario_clienteModel;
use Illuminate\Database\Eloquent\Model;

class ClientController extends CatalogController
{
    /** Disponible para cualquier usuario con sesión, para completar el formulario de muestra. */
    public function findByDocument($document, RecordRequest $request)
    {
        return $this->respond(usuario_clienteModel::where('documento', $document)->firstOrFail([
            'documento', 'NombreCompleto',
        ]));
    }

    protected function newModel(): Model
    {
        return new usuario_clienteModel();
    }

    protected function requestClass(): string
    {
        return ClientRequest::class;
    }

    protected function service(): CatalogService
    {
        return app(ClientService::class);
    }

    protected function searchColumns(): array
    {
        return ['documento', 'NombreCompleto', 'Correo'];
    }
}
