<?php

namespace App\Http;

use Illuminate\Http\Request;
use Illuminate\Support\Facades\Cookie;

/**
 * Galleta que dura más que la sesión: distingue "su sesión terminó" de quien nunca ha ingresado.
 * No identifica a nadie ni da acceso.
 */
class SignedInMarker
{
    private const NAME = 'h2o_signed_in';
    private const MINUTES = 43200;

    public static function remember(): void
    {
        Cookie::queue(self::NAME, '1', self::MINUTES);
    }

    public static function forget(): void
    {
        Cookie::queue(Cookie::forget(self::NAME));
    }

    public static function exists(Request $request): bool
    {
        return $request->cookie(self::NAME) !== null;
    }
}
