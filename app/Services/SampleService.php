<?php

namespace App\Services;

use App\Exceptions\BusinessException;
use App\muestrasModel;
use App\resultadoModel;
use App\usuario_clienteModel;
use Illuminate\Database\QueryException;
use Illuminate\Support\Facades\DB;

class SampleService
{
    private const DUPLICATE_ENTRY = 1062;

    /**
     * Guarda la muestra. El nombre solo sirve para registrar un cliente nuevo: desde una muestra
     * nunca se cambia el de un cliente existente, que es tarea del módulo de clientes.
     */
    public function save(muestrasModel $sample, array $data): muestrasModel
    {
        return DB::transaction(function () use ($sample, $data) {
            if (! empty($data['NombreCompleto'])) {
                $this->ensureClientExists((int) $data['documento'], $data['NombreCompleto']);
            }
            unset($data['NombreCompleto']);
            $sample->forceFill($data)->save();

            return $sample;
        });
    }

    /** Registra el cliente nuevo; si otra petición simultánea lo creó primero, se usa ese. */
    private function ensureClientExists(int $document, string $name): void
    {
        try {
            usuario_clienteModel::firstOrCreate(['documento' => $document], ['NombreCompleto' => $name]);
        } catch (QueryException $exception) {
            // La transacción sigue en pie tras una clave repetida; la lectura puede no ver aún la otra fila
            if (($exception->errorInfo[1] ?? null) !== self::DUPLICATE_ENTRY) {
                throw $exception;
            }
        }
    }

    /** Una muestra con resultados no se elimina, para no dejar resultados huérfanos. */
    public function delete(muestrasModel $sample): void
    {
        if (resultadoModel::where('id_muestra', $sample->id_muestra)->exists()) {
            throw new BusinessException(409, 'La muestra tiene resultados registrados y no se puede eliminar.');
        }

        $sample->delete();
    }
}
