<?php

namespace App\Services;

use App\User;
use Illuminate\Support\Facades\Hash;

/** Escritura de cuentas para la web y la API: hash de la clave, revocación de tokens y reglas de borrado. */
class UserService
{
    private const DISABLED = 1;

    private $rules;
    private $tokens;

    public function __construct(UserAccountRules $rules, TokenService $tokens)
    {
        $this->rules = $rules;
        $this->tokens = $tokens;
    }

    /** @param array $data Datos validados; una contraseña vacía conserva la actual. */
    public function save(User $user, array $data): User
    {
        $isNewPassword = ! empty($data['password']);
        $attributes = [
            'name' => $data['name'],
            'email' => $data['email'],
            'Tipo_usuario' => (int) $data['Tipo_usuario'],
        ];
        if ($isNewPassword) {
            $attributes['password'] = Hash::make($data['password']);
        }
        $isExisting = $user->exists;
        $user->forceFill($attributes)->save();
        if ($isExisting && $isNewPassword) {
            $this->tokens->revokeAll($user->id);
        }

        return $user;
    }

    public function changeStatus(User $actor, User $user, int $status): User
    {
        $this->rules->ensureCanManage($actor, $user);
        $this->rules->ensureNotSelf($actor, $user);
        $user->forceFill(['estado' => $status])->save();
        if ($status === self::DISABLED) {
            $this->tokens->revokeAll($user->id);
        }

        return $user;
    }

    public function delete(User $actor, User $user): void
    {
        $this->rules->ensureCanManage($actor, $user);
        $this->rules->ensureNotSelf($actor, $user);
        $this->rules->ensureCanDelete($user->id);
        $user->delete();
    }
}
