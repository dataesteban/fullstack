<?php

namespace App\Services;

use App\User;
use Illuminate\Support\Facades\Hash;

/** Verifica la clave tardando lo mismo exista o no la cuenta. */
class PasswordCheck
{
    public function matches(?User $user, string $password): bool
    {
        if ($user === null) {
            // Un cálculo del mismo costo que comparar contra un hash guardado
            Hash::make($password);

            return false;
        }

        return Hash::check($password, $user->password);
    }
}
