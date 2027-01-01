<?php

namespace App\Http\Middleware;

use App\Services\TokenService;
use Illuminate\Cache\RateLimiter;
use Illuminate\Routing\Middleware\ThrottleRequests;

/**
 * Cupo de la API por usuario: varias personas detrás de la misma IP no se quitan solicitudes entre sí.
 *
 * El limitador corre antes que la autenticación, así que lee el usuario del token. Sin un token válido el cupo
 * es por IP. Los intentos de ingreso los cuenta aparte LoginThrottle.
 */
class ThrottleByUser extends ThrottleRequests
{
    private $tokens;

    public function __construct(RateLimiter $limiter, TokenService $tokens)
    {
        parent::__construct($limiter);
        $this->tokens = $tokens;
    }

    protected function resolveRequestSignature($request)
    {
        $plainToken = (string) $request->bearerToken();
        $token = $plainToken === '' ? null : $this->tokens->findValid($plainToken);

        return $token === null ? parent::resolveRequestSignature($request) : sha1((string) $token->user_id);
    }
}
