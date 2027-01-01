<?php

namespace App\Http\Requests;

use App\usuario_clienteModel;
use Illuminate\Validation\Rule;

class ClientRequest extends AppFormRequest
{
    /** Un registro que no existe es 404 aunque los datos también estén mal. */
    protected function prepareForValidation()
    {
        if ($this->recordId() !== null) {
            usuario_clienteModel::findOrFail($this->recordId());
        }
    }

    public function rules()
    {
        $unique = Rule::unique('usuario_cliente', 'documento')->ignore($this->recordId(), 'idCliente');

        return [
            'documento' => ['required', 'integer', 'between:1,2147483647', $unique],
            'NombreCompleto' => 'required|string|max:70',
            'Genero' => 'nullable|in:M,F',
            'Correo' => 'nullable|email|max:50',
            'Telefono' => 'nullable|digits_between:1,18',
        ];
    }
}
