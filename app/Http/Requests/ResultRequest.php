<?php

namespace App\Http\Requests;

use App\Irca\Measurements;

/** Valores de un resultado. La muestra solo se indica al crear. */
class ResultRequest extends AppFormRequest
{
    public function rules()
    {
        $rules = ['fecha_resultado' => 'required|date_format:Y-m-d'];
        if ($this->recordId() === null) {
            $rules['id_muestra'] = 'required|integer|between:1,2147483647';
        }
        foreach (Measurements::KEYS as $key) {
            $rules[$key] = ['nullable', 'regex:' . Measurements::VALUE_PATTERN];
        }

        return $rules;
    }
}
