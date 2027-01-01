<?php

namespace App\Http\Requests;

use App\encargado_muestraModel;

/** Encargado de muestra. */
class SupervisorRequest extends AppFormRequest
{
    /** Un registro que no existe es 404 aunque los datos también estén mal. */
    protected function prepareForValidation()
    {
        if ($this->recordId() !== null) {
            encargado_muestraModel::findOrFail($this->recordId());
        }
    }

    public function rules()
    {
        return [
            'Nombre_completo' => 'required|string|max:70',
            'Cargo' => 'required|in:aprendiz,instructor',
            'Genero' => 'required|in:M,F',
            'Correo' => 'required|email|max:50',
            'Telefono' => 'required|digits_between:1,18',
        ];
    }
}
