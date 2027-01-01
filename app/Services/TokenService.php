<?php

namespace App\Services;

use App\ApiToken;
use Illuminate\Support\Str;

/** Tokens de sesión de la API: se entregan una sola vez y en la base solo queda su hash. */
class TokenService
{
    private const TOKEN_LENGTH = 64;

    /** @return array{0: string, 1: \Illuminate\Support\Carbon} Token en claro y fecha de vencimiento. */
    public function issue(int $userId): array
    {
        ApiToken::where('user_id', $userId)->where('expires_at', '<=', now())->delete();

        $plainToken = Str::random(self::TOKEN_LENGTH);
        $expiresAt = now()->addHours(config('api.token_hours'));
        ApiToken::create([
            'user_id' => $userId,
            'token_hash' => $this->hashToken($plainToken),
            'expires_at' => $expiresAt,
        ]);

        return [$plainToken, $expiresAt];
    }

    public function findValid(string $plainToken): ?ApiToken
    {
        return ApiToken::with('user')
            ->where('token_hash', $this->hashToken($plainToken))
            ->where('expires_at', '>', now())
            ->first();
    }

    public function revoke(string $plainToken): void
    {
        ApiToken::where('token_hash', $this->hashToken($plainToken))->delete();
    }

    public function revokeAll(int $userId): void
    {
        ApiToken::where('user_id', $userId)->delete();
    }

    private function hashToken(string $plainToken): string
    {
        return hash('sha256', $plainToken);
    }
}
