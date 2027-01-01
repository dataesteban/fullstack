<?php

namespace App\Http\Requests;

use App\Services\UserAccountRules;
use App\User;
use Illuminate\Validation\Rule;

class UserRequest extends AppFormRequest
{
    /** El permiso se decide antes de validar los datos: el Admin. secundario recibe 403, no 422. */
    public function authorize()
    {
        $rules = app(UserAccountRules::class);
        $target = $this->recordId() === null ? null : User::findOrFail($this->recordId());
        $rules->ensureCanManage($this->user(), $target);
        if ($rules->isAcceptedRole($this->input('Tipo_usuario'))) {
            $rules->ensureCanAssign($this->user(), (int) $this->input('Tipo_usuario'));
        }

        return true;
    }

    public function rules()
    {
        // La regla "in" de Laravel compara sin estricto y daría por bueno "00"
        $exactRole = function ($attribute, $value, $fail) {
            if (! app(UserAccountRules::class)->isAcceptedRole($value)) {
                $fail('El rol debe ser 0, 1 o 2.');
            }
        };
        $isNew = $this->recordId() === null;

        return [
            'name' => 'required|string|max:255',
            'email' => ['required', 'email', 'max:255', Rule::unique('users', 'email')->ignore($this->recordId())],
            'password' => [$isNew ? 'required' : 'nullable', 'string', 'min:8', 'max:72'],
            // Solo la envía el formulario web de registro
            'password_confirmation' => 'sometimes|same:password',
            'Tipo_usuario' => ['required', $exactRole],
        ];
    }
}
