<?php

namespace App\Http\Middleware;

use App\Exceptions\BusinessException;
use App\Services\TokenService;
use Closure;
use Illuminate\Support\Facades\Auth;

class AuthenticateApiToken
{
    private $tokens;

    public function __construct(TokenService $tokens)
    {
        $this->tokens = $tokens;
    }

    public function handle($request, Closure $next)
    {
        $plainToken = (string) $request->bearerToken();
        $token = $plainToken === '' ? null : $this->tokens->findValid($plainToken);
        if ($token === null || $token->user === null) {
            throw new BusinessException(401, 'Inicie sesión para continuar.');
        }
        if ((int) $token->user->estado === 1) {
            $this->tokens->revokeAll($token->user_id);
            throw new BusinessException(401, 'Su usuario está deshabilitado.');
        }

        Auth::setUser($token->user);

        return $next($request);
    }
}
