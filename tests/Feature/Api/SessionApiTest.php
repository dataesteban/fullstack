<?php

namespace Tests\Feature\Api;

use App\ApiToken;
use Tests\DatabaseTestCase;

class SessionApiTest extends DatabaseTestCase
{
    public function testLoginReturnsATokenStoredOnlyAsHash()
    {
        $user = $this->createUser(self::ADMINISTRATIVE);

        $response = $this->postJson('/api/sesion', ['email' => $user->email, 'password' => self::PASSWORD]);

        $response->assertStatus(201)->assertJsonMissing(['password' => $user->password]);
        $token = $response->json('data.token');
        $this->assertSame(hash('sha256', $token), ApiToken::where('user_id', $user->id)->value('token_hash'));
        $this->getJson('/api/perfil', ['Authorization' => "Bearer $token"])->assertOk();
    }

    public function testWrongPasswordIsRejected()
    {
        $user = $this->createUser(self::ADMIN);

        $this->postJson('/api/sesion', ['email' => $user->email, 'password' => 'otra-clave'])
            ->assertStatus(401)
            ->assertJsonPath('codigo', 'NO_AUTENTICADO')
            ->assertJsonPath('mensaje', 'Correo o contraseña incorrectos.');
    }

    public function testDisabledUserCannotLogIn()
    {
        $user = $this->createUser(self::ADMIN, 1);

        $this->postJson('/api/sesion', ['email' => $user->email, 'password' => self::PASSWORD])->assertStatus(403);
    }

    public function testTokenStopsWorkingWhenUserIsDisabled()
    {
        $user = $this->createUser(self::ADMIN);
        $headers = $this->loginAs($user);
        $user->forceFill(['estado' => 1])->save();

        $this->getJson('/api/muestras', $headers)->assertStatus(401);
        $this->assertSame(0, ApiToken::where('user_id', $user->id)->count());
    }

    public function testLogoutRevokesTheToken()
    {
        $headers = $this->loginAs($this->createUser(self::ADMIN));

        $this->deleteJson('/api/sesion', [], $headers)->assertStatus(204);

        $this->getJson('/api/perfil', $headers)->assertStatus(401);
    }

    public function testLoggingOutWorksWithTheQuotaUsedUp()
    {
        $headers = $this->loginAs($this->createUser(self::ADMIN));
        for ($request = 1; $request <= 60; $request++) {
            $this->getJson('/api/perfil', $headers)->assertOk();
        }
        $this->getJson('/api/perfil', $headers)->assertStatus(429);

        $this->deleteJson('/api/sesion', [], $headers)
            ->assertStatus(204)
            ->assertHeaderMissing('X-RateLimit-Limit');
        $this->assertSame(0, ApiToken::count());
    }

    public function testExpiredTokenIsRejected()
    {
        $headers = $this->loginAs($this->createUser(self::ADMIN));
        ApiToken::query()->update(['expires_at' => now()->subMinute()]);

        $this->getJson('/api/perfil', $headers)->assertStatus(401);
    }

    public function testLoginAttemptsAreLimited()
    {
        $credentials = ['email' => 'prueba@h2olab.test', 'password' => 'mala'];
        for ($attempt = 1; $attempt <= 5; $attempt++) {
            $this->postJson('/api/sesion', $credentials)->assertStatus(401);
        }

        $this->postJson('/api/sesion', $credentials)->assertStatus(429);
        // El cupo es por IP y correo: otra persona en la misma red puede entrar
        $this->postJson('/api/sesion', ['email' => 'otra@h2olab.test'] + $credentials)->assertStatus(401);
    }
}
