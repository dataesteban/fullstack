<?php

namespace App\Exceptions;

/** El cuerpo dice ser JSON y no se puede leer: no hay campos que señalar. */
class MalformedBodyException extends BusinessException
{
    public function __construct()
    {
        parent::__construct(422, 'El cuerpo no es un JSON válido');
    }
}
