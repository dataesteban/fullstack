<?php

namespace App\Http\Controllers;

use Illuminate\Foundation\Auth\Access\AuthorizesRequests;
use Illuminate\Foundation\Bus\DispatchesJobs;
use Illuminate\Foundation\Validation\ValidatesRequests;
use Illuminate\Routing\Controller as BaseController;

class Controller extends BaseController
{
    use AuthorizesRequests, DispatchesJobs, ValidatesRequests;

    /**
     * Respuesta de una escritura que salió bien. La página que envió por detrás muestra el aviso ella
     * misma; si se dejara en la sesión, volvería a salir en la página siguiente.
     */
    protected function finish(string $url, string $message)
    {
        if (request()->expectsJson()) {
            return response()->json(['message' => $message]);
        }

        return redirect($url)->with('status', $message);
    }
}
