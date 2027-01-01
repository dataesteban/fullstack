<?php

namespace App\Http\Controllers;

/** Consulta ligera del pie de página para saber si el servidor responde. */
class ServerStatusController extends Controller
{
    public function show()
    {
        return response()->noContent();
    }
}
