<?php

namespace App\Http\Requests;

use App\Irca\Measurements;
use App\parametroModel;
use Illuminate\Validation\Rule;

/** Los parámetros con puntaje IRCA (los de la resolución) no cambian de puntaje ni de nom_bd. */
class ParameterRequest extends AppFormRequest
{
    private $current;

    protected function prepareForValidation()
    {
        // Los límites se guardan con punto decimal aunque lleguen con coma
        foreach (['minimo', 'maximo'] as $field) {
            if (is_string($this->input($field))) {
                $this->merge([$field => str_replace(',', '.', $this->input($field))]);
            }
        }
        $this->current = $this->recordId() === null ? null : parametroModel::findOrFail($this->recordId());
    }

    public function rules()
    {
        $limit = ['required', 'regex:' . Measurements::VALUE_PATTERN];
        $unique = Rule::unique('parametros', 'nom_bd')->ignore($this->recordId(), 'id_parametro');
        $minimum = Measurements::toNumber($this->input('minimo'));

        return [
            'Nom_parametro' => 'required|string|max:100',
            'nom_bd' => ['nullable', Rule::in(Measurements::KEYS), $unique],
            'Unidad_medida' => 'required|string|max:30',
            'metodo' => 'required|string|max:100',
            'minimo' => $limit,
            'maximo' => array_merge($limit, $minimum === null ? [] : ['numeric', 'min:' . $minimum]),
            'puntaje_irca' => 'nullable|numeric|between:0,100',
        ];
    }

    public function withValidator($validator)
    {
        $validator->after(function ($validator) {
            $this->ensureIrcaFieldsUnchanged($validator->errors());
        });
    }

    /** Se pueden reenviar con el mismo valor (la API manda el registro completo), pero no cambiar. */
    private function ensureIrcaFieldsUnchanged($errors): void
    {
        if ($this->current === null || $this->current->puntaje_irca === null) {
            return;
        }
        if ($this->exists('nom_bd') && $this->input('nom_bd') !== $this->current->nom_bd) {
            $errors->add('nom_bd', 'El nom_bd de un parámetro de la resolución no se puede cambiar.');
        }
        $isSameScore = Measurements::toNumber($this->input('puntaje_irca'))
            === Measurements::toNumber($this->current->puntaje_irca);
        if ($this->exists('puntaje_irca') && ! $isSameScore) {
            $errors->add('puntaje_irca', 'El puntaje de un parámetro de la resolución no se puede cambiar.');
        }
    }
}
