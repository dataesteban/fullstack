<?php

namespace App\Presenters;

use App\Exceptions\SupportCode;

/** Textos base de los avisos web; los mismos de resources/js/modules/notice-rules.js. */
class Notice
{
    public const SAVED = 'Los cambios se guardaron.';
    public const VALIDATION = 'Revise los campos marcados.';
    public const SESSION = 'Su sesión terminó. Ingrese de nuevo.';
    public const SERVER = 'Tuvimos un problema. Intente de nuevo.';

    public static function describeServerFailure(): string
    {
        return self::SERVER . ' Código de soporte: ' . SupportCode::getCurrent() . '.';
    }
}
