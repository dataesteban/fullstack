<?php

namespace App\Http\Requests;

use App\Services\ParameterCatalog;
use Illuminate\Contracts\Validation\Validator;
use Illuminate\Support\Facades\Validator as ValidatorFactory;

/**
 * Formulario web de resultados: nombra cada valor con el id del parámetro y la fecha "fecha_rrecepcion".
 * Aplica las reglas de la API y devuelve cada error al campo que envió el navegador.
 */
class WebResultRequest extends ResultRequest
{
    /** nombre en las reglas => nombre en el formulario */
    private $formFields = [];

    protected function prepareForValidation()
    {
        $this->formFields = $this->mapFormFields();
        foreach ($this->formFields as $key => $field) {
            if ($this->has($field)) {
                $this->merge([$key => $this->input($field)]);
            }
        }
    }

    /** El navegador envía cada valor con el id del parámetro: los errores de entrada lo nombran en español. */
    protected function describeField($field): string
    {
        $key = array_search((string) $field, $this->mapFormFields(), true);

        return parent::describeField($key === false ? $field : $key);
    }

    private function mapFormFields(): array
    {
        $fields = ['fecha_resultado' => 'fecha_rrecepcion'];
        foreach (app(ParameterCatalog::class)->findMeasuredParameters() as $parameter) {
            $fields[$parameter->nom_bd] = (string) $parameter->id_parametro;
        }

        return $fields;
    }

    protected function failedValidation(Validator $validator)
    {
        $translated = ValidatorFactory::make([], []);
        foreach ($validator->errors()->messages() as $key => $messages) {
            $translated->errors()->add($this->formFields[$key] ?? $key, $messages[0]);
        }

        parent::failedValidation($translated);
    }
}
