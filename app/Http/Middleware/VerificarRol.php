<?php

namespace App\Http\Middleware;

use Closure;

class VerificarRol
{
    /**
     * Permite el paso solo a los tipos de usuario indicados en la ruta.
     */
    public function handle($request, Closure $next, ...$rolesPermitidos)
    {
        abort_unless(in_array((string) $request->user()->Tipo_usuario, $rolesPermitidos, true), 403);

        return $next($request);
    }
}
