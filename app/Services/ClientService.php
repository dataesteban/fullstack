<?php

namespace App\Services;

use App\Exceptions\BusinessException;
use App\muestrasModel;
use App\resultadoModel;
use Illuminate\Database\Eloquent\Model;
use Illuminate\Support\Facades\DB;

class ClientService extends CatalogService
{
    /** Si cambia el documento, sus muestras lo siguen: se relacionan con el cliente por ese número. */
    public function save(Model $client, array $data): Model
    {
        return DB::transaction(function () use ($client, $data) {
            $previousDocument = $client->documento;
            parent::save($client, $data);
            if ($previousDocument !== null && (int) $previousDocument !== (int) $client->documento) {
                muestrasModel::where('documento', $previousDocument)->update(['documento' => $client->documento]);
            }

            return $client;
        });
    }

    /** Un cliente con muestras o resultados no se elimina, para no dejarlos huérfanos. */
    public function delete(Model $client): void
    {
        $hasRecords = muestrasModel::where('documento', $client->documento)->exists()
            || resultadoModel::where('idCliente', $client->idCliente)->exists();
        if ($hasRecords) {
            throw new BusinessException(409, 'El cliente tiene muestras o resultados y no se puede eliminar.');
        }

        parent::delete($client);
    }
}
