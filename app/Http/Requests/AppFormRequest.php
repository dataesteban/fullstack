<?php

namespace App\Http\Requests;

use App\Exceptions\LocatedValidationException;
use App\Exceptions\MalformedBodyException;
use Illuminate\Contracts\Validation\Validator;
use Illuminate\Foundation\Http\FormRequest;
use Illuminate\Support\Facades\Lang;
use Illuminate\Support\Facades\Validator as ValidatorFactory;
use Symfony\Component\HttpKernel\Exception\NotFoundHttpException;

/**
 * Base de las solicitudes de la web y la API.
 *
 * Valida en orden header, path, query y body, y responde con la primera parte que falle.
 * Ningún campo admite listas ni emojis (las tablas usan utf8mb3).
 * Las subclases declaran rules() (body) y, si hace falta, headerRules() y queryRules().
 */
abstract class AppFormRequest extends FormRequest
{
    /** Caracteres del plano básico, los únicos que guarda utf8mb3. */
    private const BASIC_PLANE = '/^[^\x{10000}-\x{10FFFF}]*$/u';

    /** Las contraseñas se guardan como hash y admiten cualquier carácter. */
    private const SECRET_FIELDS = ['password', 'password_confirmation'];

    private const BODY_TYPES = ['application/json', 'application/x-www-form-urlencoded', 'multipart/form-data'];

    public function validateResolved()
    {
        $this->validateHeader();
        $this->validateLocation('header', $this->findHeaders(), $this->headerRules());
        $this->validatePath();
        // El permiso sobre un registro se decide antes de opinar sobre sus datos
        if (! $this->passesAuthorization()) {
            $this->failedAuthorization();
        }
        $this->validateLocation('query', $this->query->all(), $this->queryRules());
        $this->rejectMalformedJson();
        $this->rejectUnstorable('body', $this->validationData());

        parent::validateResolved();
    }

    public function authorize()
    {
        return true;
    }

    public function rules()
    {
        return [];
    }

    /** Reglas por nombre de encabezado; solo se validan los que lleguen. */
    protected function headerRules(): array
    {
        return [];
    }

    protected function queryRules(): array
    {
        return [];
    }

    /** Identificador de la ruta, o null cuando se crea. Cada ruta tiene a lo sumo uno. */
    public function recordId(): ?string
    {
        $parameters = array_values($this->route()->parameters());

        return $parameters[0] ?? null;
    }

    public function validationData()
    {
        // array_replace y no array_merge: los campos del resultado tienen nombres numéricos
        return array_replace($this->getInputSource()->all(), $this->allFiles());
    }

    protected function failedValidation(Validator $validator)
    {
        throw (new LocatedValidationException($validator, 'body'))->redirectTo($this->getRedirectUrl());
    }

    private function validateHeader(): void
    {
        if (! $this->is('api/*') || $this->getContent() === '') {
            return;
        }
        $type = trim(explode(';', (string) $this->header('Content-Type'))[0]);
        if (! in_array($type, self::BODY_TYPES, true)) {
            $this->fail('header', ['Content-Type' => 'Envíe los datos como application/json.']);
        }
    }

    protected function validatePath(): void
    {
        $rules = [];
        foreach (array_keys($this->route()->parameters()) as $name) {
            $rules[$name] = 'integer|between:1,2147483647';
        }
        $validator = ValidatorFactory::make($this->route()->parameters(), $rules);
        if (! $validator->fails()) {
            return;
        }
        // En la web una dirección mal escrita es una página que no existe
        if (! $this->is('api/*')) {
            throw new NotFoundHttpException();
        }

        throw new LocatedValidationException($validator, 'path');
    }

    private function findHeaders(): array
    {
        $names = array_filter(array_keys($this->headerRules()), function (string $name) {
            return $this->headers->has($name);
        });
        $values = [];
        foreach ($names as $name) {
            $values[$name] = (string) $this->header($name);
        }

        return $values;
    }

    private function validateLocation(string $location, array $data, array $rules): void
    {
        $this->rejectUnstorable($location, $data);
        $validator = ValidatorFactory::make($data, $rules, $this->messages(), $this->attributes());
        if ($validator->fails()) {
            throw new LocatedValidationException($validator, $location);
        }
    }

    private function rejectMalformedJson(): void
    {
        if ($this->isJson() && $this->getContent() !== '' && ! is_array(json_decode($this->getContent(), true))) {
            throw new MalformedBodyException();
        }
    }

    protected function rejectUnstorable(string $location, array $data): void
    {
        $errors = [];
        foreach ($data as $field => $value) {
            if (is_array($value)) {
                $errors[$field] = 'El campo ' . $this->describeField($field) . ' debe ser un solo valor.';
            } elseif ($this->isUnstorableText($field, $value)) {
                $errors[$field] = 'El campo ' . $this->describeField($field) . ' no admite emojis ni símbolos especiales.';
            }
        }
        if ($errors !== []) {
            $this->fail($location, $errors);
        }
    }

    protected function describeField($field): string
    {
        return Lang::has("validation.attributes.$field") ? Lang::get("validation.attributes.$field") : (string) $field;
    }

    private function isUnstorableText($field, $value): bool
    {
        return is_string($value)
            && ! in_array($field, self::SECRET_FIELDS, true)
            && preg_match(self::BASIC_PLANE, $value) !== 1;
    }

    private function fail(string $location, array $errors): void
    {
        $validator = ValidatorFactory::make([], []);
        foreach ($errors as $field => $message) {
            $validator->errors()->add($field, $message);
        }

        throw (new LocatedValidationException($validator, $location))->redirectTo($this->getRedirectUrl());
    }
}
