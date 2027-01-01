<?php

namespace Tests\Feature;

use App\User;
use Tests\DatabaseTestCase;

/** El Admin. secundario no puede obtener un Administrador disfrazando el rol, ni por web ni por API. */
class RoleValidationTest extends DatabaseTestCase
{
    /** Marca para enviar la petición sin el campo. */
    private const ABSENT = 'ausente';

    public function disguisedRoles(): array
    {
        return [
            'doble cero' => ['00'], 'con espacio' => [' 0'], 'decimal' => ['0.0'], 'menos cero' => ['-0'],
            'vacío' => [''], 'nulo' => [null], 'falso' => [false], 'lista' => [['0']], 'ausente' => [self::ABSENT],
        ];
    }

    /** @dataProvider disguisedRoles */
    public function testWebNeverGrantsAdministrator($role)
    {
        $secondary = $this->createUser(self::SECONDARY_ADMIN);
        $data = $this->userData($role);

        $create = $this->actingAs($secondary)->postJson('/register', $data);
        $edit = $this->actingAs($secondary)->putJson("/users/{$secondary->id}", $data);

        $this->assertRejected($create, $edit, $secondary);
    }

    /** @dataProvider disguisedRoles */
    public function testApiNeverGrantsAdministrator($role)
    {
        $secondary = $this->createUser(self::SECONDARY_ADMIN);
        $headers = $this->loginAs($secondary);
        $data = $this->userData($role);

        $create = $this->postJson('/api/usuarios', $data, $headers);
        $edit = $this->putJson("/api/usuarios/{$secondary->id}", $data, $headers);

        $this->assertRejected($create, $edit, $secondary);
    }

    public function testExactRolesAreStoredAsSent()
    {
        $secondary = $this->createUser(self::SECONDARY_ADMIN);

        $this->actingAs($secondary)->post('/register', $this->userData('2'))->assertRedirect('/users');

        $this->assertEquals(self::ADMINISTRATIVE, User::where('email', 'prueba.rol@h2olab.test')->value('Tipo_usuario'));
    }

    public function testAdministratorAlsoNeedsAnExactRole()
    {
        $admin = $this->createUser(self::ADMIN);

        $this->actingAs($admin)->postJson('/register', $this->userData('00'))->assertStatus(422);
    }

    private function userData($role): array
    {
        $data = [
            'name' => 'PRUEBA rol', 'email' => 'prueba.rol@h2olab.test',
            'password' => self::PASSWORD, 'Tipo_usuario' => $role,
        ];
        if ($role === self::ABSENT) {
            unset($data['Tipo_usuario']);
        }

        return $data;
    }

    private function assertRejected($create, $edit, User $secondary): void
    {
        // " 0" llega recortado como "0" y se niega con 403; el resto es un dato inválido
        $this->assertContains($create->getStatusCode(), [403, 422]);
        $this->assertContains($edit->getStatusCode(), [403, 422]);
        $this->assertSame(0, User::where('Tipo_usuario', self::ADMIN)->count());
        $this->assertEquals(self::SECONDARY_ADMIN, $secondary->fresh()->Tipo_usuario);
    }
}
