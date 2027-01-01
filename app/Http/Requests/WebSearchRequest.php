<?php

namespace App\Http\Requests;

/** Las búsquedas de la web llevan el texto en la ruta, no en la consulta. */
class WebSearchRequest extends AppFormRequest
{
    protected function validatePath(): void
    {
        $this->rejectUnstorable('path', $this->route()->parameters());
    }
}
