<?php

namespace App\Http\Middleware;

use Closure;

/**
 * Las peticiones que hace la página por detrás no consumen los mensajes de la sesión; sin esto
 * se pierden los errores del formulario si el navegador aún está cargando listas.
 */
class KeepFlashOnAjax
{
    public function handle($request, Closure $next)
    {
        if ($request->ajax()) {
            $request->session()->reflash();
        }

        return $next($request);
    }
}
