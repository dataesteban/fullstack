<?php

namespace App\Exceptions;

/** Código que une el aviso que ve el usuario con la línea del log; uno por petición. */
class SupportCode
{
    private const KEY = 'idError';

    public static function getCurrent(): string
    {
        $attributes = request()->attributes;
        if (! $attributes->has(self::KEY)) {
            $attributes->set(self::KEY, bin2hex(random_bytes(3)));
        }

        return $attributes->get(self::KEY);
    }
}
