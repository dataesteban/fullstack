<?php

namespace App\Http\Requests;

use App\usuario_clienteModel;
use Illuminate\Validation\Rule;

/** Muestra completa, al crear o editar. */
class SampleRequest extends AppFormRequest
{
    public const SUBMISSION_KEY_HEADER = 'X-Clave-Envio';

    /** El largo se limita porque la columna es texto y "1." seguido de ceros también es un número. */
    private const COORDINATE = ['required', 'numeric', 'regex:/^.{1,20}$/'];
    private const TIME = ['required', 'regex:/^([01]\d|2[0-3]):[0-5]\d(:[0-5]\d)?$/'];
    private const OPTIONAL_TEXT = 'nullable|string|max:100';

    protected function prepareForValidation()
    {
        foreach (['longitud', 'latitud', 'altitud'] as $field) {
            if (is_string($this->input($field))) {
                $this->merge([$field => str_replace(',', '.', $this->input($field))]);
            }
        }
    }

    protected function headerRules(): array
    {
        // Solo el alta por la API la admite; si el encabezado llega, debe ser un UUID
        return $this->is('api/muestras') && $this->isMethod('post')
            ? [self::SUBMISSION_KEY_HEADER => 'filled|uuid']
            : [];
    }

    public function rules()
    {
        $document = $this->input('documento');
        // Sin un documento válido no se sabe si el cliente es nuevo: basta el error del documento
        $isNewClient = is_scalar($document) && ctype_digit((string) $document)
            && ! usuario_clienteModel::where('documento', (int) $document)->exists();
        $municipalityInDepartment = Rule::exists('municipios', 'id_municipio')
            ->where('id_departamento', (int) $this->input('id_departamento'));

        return [
            'documento' => 'required|integer|between:1,2147483647',
            'NombreCompleto' => [$isNewClient ? 'required' : 'nullable', 'string', 'max:70'],
            'fecha_rrecepcion' => 'required|date_format:Y-m-d',
            'hora_rrecepcion' => self::TIME,
            'fecha_muestreo' => 'required|date_format:Y-m-d',
            'hora_muestreo' => self::TIME,
            'punto_muestreo' => 'required|string|max:100',
            'direccion' => 'required|string|max:100',
            'tipo_muestra' => 'required|in:Compuesta,Simple,Integrada',
            'Observaciones' => 'nullable|string|max:300',
            'Caudal' => self::OPTIONAL_TEXT,
            'Temperatura' => self::OPTIONAL_TEXT,
            'PH' => self::OPTIONAL_TEXT,
            'Conductividad' => self::OPTIONAL_TEXT,
            'Volumen' => self::OPTIONAL_TEXT,
            'Tiempo' => self::OPTIONAL_TEXT,
            'longitud' => array_merge(self::COORDINATE, ['between:-180,180']),
            'latitud' => array_merge(self::COORDINATE, ['between:-90,90']),
            'altitud' => array_merge(self::COORDINATE, ['between:-500,9000']),
            'id_departamento' => 'required|integer|exists:departamentos,id_departamento',
            'id_municipio' => ['required', 'integer', $municipalityInDepartment],
        ];
    }

    public function messages()
    {
        $tooLong = 'El campo :attribute admite máximo 20 caracteres.';

        $invalidKey = 'La clave de envío debe ser un UUID.';

        return [
            self::SUBMISSION_KEY_HEADER . '.filled' => $invalidKey,
            self::SUBMISSION_KEY_HEADER . '.uuid' => $invalidKey,
            'NombreCompleto.required' => 'Este cliente es nuevo: escriba su nombre.',
            'longitud.regex' => $tooLong,
            'latitud.regex' => $tooLong,
            'altitud.regex' => $tooLong,
        ];
    }
}
