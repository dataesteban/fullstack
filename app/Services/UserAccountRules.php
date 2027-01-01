<?php

namespace App\Services;

use App\Exceptions\BusinessException;
use App\resultadoModel;
use App\User;

/** Reglas sobre las cuentas de usuario, compartidas por la web y la API. */
class UserAccountRules
{
    public const ADMIN = 0;

    /** Únicas formas admitidas de un rol: el entero exacto o su texto de un dígito. */
    private const ACCEPTED_ROLES = [0, 1, 2, '0', '1', '2'];

    public function isAcceptedRole($role): bool
    {
        return in_array($role, self::ACCEPTED_ROLES, true);
    }

    /** El Admin. secundario no puede modificar administradores. */
    public function ensureCanManage(User $actor, ?User $target): void
    {
        if (! $this->isAdmin($actor) && $target !== null && $this->isAdmin($target)) {
            $this->deny();
        }
    }

    /** El Admin. secundario no puede crear ni ascender a nadie a Administrador. */
    public function ensureCanAssign(User $actor, int $role): void
    {
        if (! $this->isAdmin($actor) && $role === self::ADMIN) {
            $this->deny();
        }
    }

    public function ensureNotSelf(User $actor, User $target): void
    {
        if ($actor->id === $target->id) {
            throw new BusinessException(403, 'No puede deshabilitar ni eliminar su propia cuenta.');
        }
    }

    /** Quien firmó resultados se conserva, para que no queden sin encargado. */
    public function ensureCanDelete(int $userId): void
    {
        if (resultadoModel::where('id_encargado', $userId)->exists()) {
            throw new BusinessException(
                409,
                'El usuario firmó resultados y no se puede eliminar. Puede deshabilitarlo.'
            );
        }
    }

    private function isAdmin(User $user): bool
    {
        return (int) $user->Tipo_usuario === self::ADMIN;
    }

    private function deny(): void
    {
        throw new BusinessException(403, 'Solo un Administrador puede gestionar cuentas de Administrador.');
    }
}
