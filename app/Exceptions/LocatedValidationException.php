<?php

namespace App\Exceptions;

use Illuminate\Validation\ValidationException;

/** Error de validación que sabe en qué parte de la solicitud ocurrió (header, path, query o body). */
class LocatedValidationException extends ValidationException
{
    private $location;

    public function __construct($validator, string $location)
    {
        parent::__construct($validator);
        $this->location = $location;
    }

    public function getLocation(): string
    {
        return $this->location;
    }
}
