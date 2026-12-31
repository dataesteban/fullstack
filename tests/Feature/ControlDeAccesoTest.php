<?php

namespace Tests\Feature;

use App\User;
use Tests\TestCase;

class ControlDeAccesoTest extends TestCase
{
    private const ADMIN = 0;
    private const ADMIN_SECUNDARIO = 1;
    private const ADMINISTRATIVO = 2;

    /** Usuario en memoria: estas pruebas no tocan la base de datos. */
    private function usuario(int $tipo, int $estado = 0): User
    {
        return (new User())->forceFill([
            'id' => 99, 'name' => 'Prueba', 'email' => 'prueba@h2olab.test',
            'Tipo_usuario' => $tipo, 'estado' => $estado,
        ]);
    }

    /** @dataProvider rutasProtegidas */
    public function testSinSesionRedirigeAlLogin(string $metodo, string $ruta)
    {
        $this->call($metodo, $ruta)->assertRedirect('/login');
    }

    public function rutasProtegidas(): array
    {
        return [
            ['GET', '/users'], ['POST', '/register'], ['DELETE', '/users/1'],
            ['GET', '/tomaMuestras'], ['DELETE', '/tomaMuestras/1'],
            ['GET', '/resultado'], ['DELETE', '/resultado/1'],
            ['GET', '/usuario_cliente'], ['GET', '/parametro'],
            ['GET', '/encargado_muestra'], ['GET', '/resultado-list-excel'],
            ['POST', '/sendbasicemail'],
        ];
    }

    /** @dataProvider rutasDeAdministrador */
    public function testAdministrativoNoAccedeAGestion(string $metodo, string $ruta)
    {
        $this->actingAs($this->usuario(self::ADMINISTRATIVO))
            ->call($metodo, $ruta)
            ->assertStatus(403);
    }

    public function rutasDeAdministrador(): array
    {
        return [
            ['GET', '/users'], ['POST', '/register'], ['DELETE', '/users/1'],
            ['GET', '/usuario_cliente'], ['GET', '/parametro'],
            ['GET', '/encargado_muestra'], ['GET', '/tomaMuestraAgregar'],
            ['POST', '/tomaMuestras'], ['DELETE', '/tomaMuestras/1'],
        ];
    }

    public function testAdministradorAbreLosFormulariosDeGestion()
    {
        foreach ([self::ADMIN, self::ADMIN_SECUNDARIO] as $tipo) {
            $this->actingAs($this->usuario($tipo))->get('/registrarUsers')->assertOk();
        }
    }

    public function testAdminSecundarioNoPuedeCrearUnAdministrador()
    {
        $this->actingAs($this->usuario(self::ADMIN_SECUNDARIO))
            ->post('/register', ['Tipo_usuario' => '0'])
            ->assertStatus(403);
    }

    public function testUsuarioDeshabilitadoPierdeLaSesion()
    {
        $this->actingAs($this->usuario(self::ADMIN, 1))
            ->get('/registrarUsers')
            ->assertRedirect('/login');
    }

    public function testElRegistroPublicoEstaCerrado()
    {
        $this->get('/register')->assertStatus(405);
    }
}
