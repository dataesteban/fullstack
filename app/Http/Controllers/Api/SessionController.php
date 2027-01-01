<?php

namespace App\Http\Controllers\Api;

use App\Exceptions\BusinessException;
use App\Http\Requests\LoginRequest;
use App\Services\LoginThrottle;
use App\Services\PasswordCheck;
use App\Services\TokenService;
use App\User;
use Illuminate\Http\Exceptions\ThrottleRequestsException;
use Illuminate\Http\Request;

class SessionController extends ApiController
{
    private $tokens;

    public function __construct(TokenService $tokens)
    {
        $this->tokens = $tokens;
    }

    public function login(LoginRequest $request, LoginThrottle $throttle, PasswordCheck $passwords)
    {
        $credentials = $request->validated();
        $ip = (string) $request->ip();
        $seconds = $throttle->reserveAttempt($credentials['email'], $ip);
        if ($seconds > 0) {
            throw new ThrottleRequestsException('Too Many Attempts.', null, ['Retry-After' => $seconds]);
        }
        $user = User::where('email', $credentials['email'])->first();
        if (! $passwords->matches($user, $credentials['password'])) {
            throw new BusinessException(401, 'Correo o contraseña incorrectos.');
        }
        $throttle->releaseAttempt($credentials['email'], $ip);
        if ((int) $user->estado === 1) {
            throw new BusinessException(403, 'Su usuario está deshabilitado.');
        }

        [$token, $expiresAt] = $this->tokens->issue($user->id);

        return $this->respond([
            'token' => $token,
            'vence' => $expiresAt->toIso8601String(),
            'usuario' => $user->only(['id', 'name', 'email', 'Tipo_usuario']),
        ], 201);
    }

    public function logout(Request $request)
    {
        $this->tokens->revoke((string) $request->bearerToken());

        return response()->json(null, 204);
    }

    public function profile(Request $request)
    {
        return $this->respond($request->user()->only(['id', 'name', 'email', 'Tipo_usuario']));
    }
}
