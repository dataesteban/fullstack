<?php

namespace App\Services;

use Illuminate\Database\Eloquent\Model;

/** Escritura de los catálogos; las subclases agregan sus reglas. */
class CatalogService
{
    public function save(Model $record, array $data): Model
    {
        $record->forceFill($data)->save();

        return $record;
    }

    public function delete(Model $record): void
    {
        $record->delete();
    }
}
