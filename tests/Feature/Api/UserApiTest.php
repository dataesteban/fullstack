<?php

namespace Tests\Feature\Api;

use App\ApiToken;
use App\User;
use Tests\DatabaseTestCase;

class UserApiTest extends DatabaseTestCase
{
    private function userData(int $role): array
    {
        return [
            'name' => 'PRUEBA nuevo', 'email' => 'prueba.nuevo@h2olab.test',
            'password' => self::PASSWORD, 'Tipo_usuario' => $role,
        ];
    }

    public function testAdministratorCreatesUsersWithoutExposingThePassword()
    {
        $headers = $this->loginAs($this->createUser(self::ADMIN));

        $response = $this->postJson('/api/usuarios', $this->userData(self::ADMIN), $headers);

        $response->assertStatus(201)->assertJsonMissing(['password' => self::PASSWORD]);
        $this->assertArrayNotHasKey('password', $response->json('data'));
        $this->assertNotSame(self::PASSWORD, User::find($response->json('data.id'))->password);
    }

    public function testSecondaryAdministratorCannotTouchAdministrators()
    {
        $admin = $this->createUser(self::ADMIN);
        $secondary = $this->createUser(self::SECONDARY_ADMIN);
        $headers = $this->loginAs($secondary);

        $this->postJson('/api/usuarios', $this->userData(self::ADMIN), $headers)->assertStatus(403);
        $this->putJson("/api/usuarios/{$admin->id}", $this->userData(self::ADMINISTRATIVE), $headers)->assertStatus(403);
        $this->putJson("/api/usuarios/{$secondary->id}", $this->userData(self::ADMIN), $headers)->assertStatus(403);
        $this->patchJson("/api/usuarios/{$admin->id}/estado", ['estado' => 1], $headers)->assertStatus(403);
        $this->deleteJson("/api/usuarios/{$admin->id}", [], $headers)->assertStatus(403);
    }

    public function testNobodyCanDisableOrDeleteTheirOwnAccount()
    {
        $admin = $this->createUser(self::ADMIN);
        $headers = $this->loginAs($admin);

        $this->patchJson("/api/usuarios/{$admin->id}/estado", ['estado' => 1], $headers)->assertStatus(403);
        $this->deleteJson("/api/usuarios/{$admin->id}", [], $headers)->assertStatus(403);
    }

    public function testDisablingAUserRevokesTheirTokens()
    {
        $target = $this->createUser(self::ADMINISTRATIVE);
        $this->loginAs($target);
        $headers = $this->loginAs($this->createUser(self::ADMIN));

        $this->patchJson("/api/usuarios/{$target->id}/estado", ['estado' => 1], $headers)->assertOk();

        $this->assertSame(0, ApiToken::where('user_id', $target->id)->count());
    }

    public function testInvalidDataReturnsSpanishErrors()
    {
        $headers = $this->loginAs($this->createUser(self::ADMIN));

        $this->postJson('/api/usuarios', ['Tipo_usuario' => 9], $headers)
            ->assertStatus(422)
            ->assertJsonValidationErrors(['name', 'email', 'password', 'Tipo_usuario'], 'errores')
            ->assertJsonFragment(['El campo nombre es obligatorio.']);
    }
}
