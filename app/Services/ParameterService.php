<?php

namespace App\Services;

use App\Exceptions\BusinessException;
use Illuminate\Database\Eloquent\Model;

class ParameterService extends CatalogService
{
    /** Los parámetros con puntaje son los de la resolución del IRCA. */
    public function delete(Model $parameter): void
    {
        if ($parameter->puntaje_irca !== null) {
            throw new BusinessException(409, 'Es un parámetro de la resolución del IRCA y no se puede eliminar.');
        }

        parent::delete($parameter);
    }
}
