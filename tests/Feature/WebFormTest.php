<?php

namespace Tests\Feature;

use App\muestrasModel;
use App\resultadoModel;
use Illuminate\Support\Facades\DB;
use Tests\DatabaseTestCase;

/** Errores por campo en los formularios web y pendientes de la web. */
class WebFormTest extends DatabaseTestCase
{
    private const NEW_CLIENT_MESSAGE = 'Este cliente es nuevo: escriba su nombre.';

    public function testNewClientWithoutNameGetsTheMessageAndKeepsWhatWasTyped()
    {
        $data = $this->sampleData(['documento' => 900555, 'NombreCompleto' => '', 'punto_muestreo' => 'PRUEBA grifo']);

        $page = $this->actingAs($this->createUser(self::ADMIN))
            ->from('/tomaMuestraAgregar')
            ->followingRedirects()
            ->post('/tomaMuestras', $data);

        $page->assertSee(self::NEW_CLIENT_MESSAGE)
            ->assertSee('data-error-for="NombreCompleto"', false)
            ->assertSee('value="PRUEBA grifo"', false)
            ->assertSee('value="900555"', false)
            ->assertSee('<option value="1"  selected >Antioquia', false);
        $this->assertSame(0, muestrasModel::where('documento', 900555)->count());
    }

    public function testNewClientWithNameIsSaved()
    {
        $data = $this->sampleData(['documento' => 900556, 'NombreCompleto' => 'PRUEBA Nueva']);

        $this->actingAs($this->createUser(self::ADMIN))->post('/tomaMuestras', $data)
            ->assertRedirect('/tomaMuestras');

        $this->assertSame('PRUEBA Nueva', DB::table('usuario_cliente')->where('documento', 900556)->value('NombreCompleto'));
        $this->assertSame(1, muestrasModel::where('documento', 900556)->count());
    }

    public function testEditingASampleRendersAndSavesItsValues()
    {
        $sampleId = $this->createSample(['tipo_muestra' => 'Integrada']);
        $admin = $this->createUser(self::ADMIN);

        $this->actingAs($admin)->get("/tomaMuestras/$sampleId")
            ->assertOk()
            ->assertSee('<option value="Integrada"  selected >', false)
            ->assertSee('PRUEBA Cliente');
        $this->actingAs($admin)->put("/tomaMuestras/$sampleId", $this->sampleData(['direccion' => 'PRUEBA otra']))
            ->assertRedirect('/tomaMuestras');

        $this->assertSame('PRUEBA otra', muestrasModel::find($sampleId)->direccion);
    }

    /** @dataProvider invalidForms */
    public function testFormsReportEachInvalidField(string $uri, array $data, array $fields)
    {
        $this->actingAs($this->createUser(self::ADMIN))->from('/home')->post($uri, $data)
            ->assertRedirect('/home')
            ->assertSessionHasErrors($fields);
    }

    public function invalidForms(): array
    {
        return [
            'usuario' => ['/register', ['name' => '', 'email' => 'no', 'password' => 'corta'],
                ['name', 'email', 'password', 'Tipo_usuario']],
            'cliente' => ['/usuario_cliente', ['documento' => 'abc'], ['documento', 'NombreCompleto']],
            'encargado' => ['/encargado_muestra', ['Correo' => 'no'], ['Nombre_completo', 'Cargo', 'Correo']],
            'parámetro' => ['/parametro', ['minimo' => 'x'], ['Nom_parametro', 'minimo', 'maximo']],
            'correo' => ['/sendbasicemail', ['email' => 'no'], ['name', 'email', 'subject', 'archivo']],
        ];
    }

    /** @dataProvider formPages */
    public function testFormPagesRender(string $uri)
    {
        $this->actingAs($this->createUser(self::ADMIN))->get($uri)->assertOk();
    }

    public function formPages(): array
    {
        return [
            ['/tomaMuestraAgregar'], ['/registrarUsers'], ['/registrarUsuario_cliente'],
            ['/registrarEncargado_muestra'], ['/registrarParametro'],
        ];
    }

    public function testTheMailPageOfASampleRenders()
    {
        $sampleId = $this->createSample();

        $this->actingAs($this->createUser(self::ADMIN))->get("/contactoForm/$sampleId")->assertOk();
    }

    public function testEditPagesRender()
    {
        $this->createSample();
        $admin = $this->createUser(self::ADMIN);
        $supervisorId = DB::table('encargado_muestra')->insertGetId([
            'Nombre_completo' => 'PRUEBA', 'Cargo' => 'aprendiz', 'Genero' => 'F',
            'Correo' => 'prueba@example.com', 'Telefono' => 1,
        ]);
        $clientId = DB::table('usuario_cliente')->value('idCliente');
        $parameterId = DB::table('parametros')->value('id_parametro');

        foreach ([
            "/users/{$admin->id}", "/usuario_cliente/$clientId", "/encargado_muestra/$supervisorId",
            "/parametro/$parameterId",
        ] as $uri) {
            $this->actingAs($admin)->get($uri)->assertOk();
        }
    }

    public function testAFailedUserEditKeepsTheTextButNeverThePassword()
    {
        $admin = $this->createUser(self::ADMIN);

        $this->actingAs($admin)->from("/users/{$admin->id}")
            ->put("/users/{$admin->id}", ['name' => 'PRUEBA', 'email' => 'no', 'password' => 'PRUEBA-clave-nueva'])
            ->assertSessionHasErrors('email');

        $this->assertSame('PRUEBA', session()->getOldInput('name'));
        $this->assertNull(session()->getOldInput('password'));
    }

    public function testResultErrorsUseTheNameOfTheFormField()
    {
        $sampleId = $this->createSample();
        $colorId = (string) DB::table('parametros')->where('nom_bd', 'color')->value('id_parametro');

        $this->actingAs($this->createUser(self::ADMINISTRATIVE))->from('/home')->post('/v_resultadoStore', [
            'id_muestra' => $sampleId, 'fecha_rrecepcion' => '', $colorId => 'mucho',
        ])->assertSessionHasErrors([$colorId, 'fecha_rrecepcion']);
    }

    public function testAValueStoredWithCommaIsShownAndKept()
    {
        $sampleId = $this->createSample();
        $user = $this->createUser(self::ADMINISTRATIVE);
        $colorId = DB::table('parametros')->where('nom_bd', 'color')->value('id_parametro');
        $this->actingAs($user)->post('/v_resultadoStore', [
            'id_muestra' => $sampleId, 'fecha_rrecepcion' => '2026-12-31', $colorId => '1',
        ]);
        $resultId = resultadoModel::where('id_muestra', $sampleId)->value('id_resultado');
        // Así lo guarda el escritorio, sin pasar por la web
        DB::table('resultado')->where('id_resultado', $resultId)->update(['color' => '0,5']);

        $this->actingAs($user)->get("/resultado/$resultId")->assertSee('value="0,5"', false);
        $this->actingAs($user)->post("/resultadoUpdate/$resultId", [
            'fecha_rrecepcion' => '2026-12-31', $colorId => '0,5',
        ])->assertRedirect('/resultado');

        $this->assertSame('0.5', resultadoModel::find($resultId)->color);
    }

    public function testBackgroundRequestsDoNotConsumeTheFormErrors()
    {
        $admin = $this->createUser(self::ADMIN);
        $this->actingAs($admin)->post('/usuario_cliente', []);

        $this->get('/usuario_clienteBuscar/-', ['X-Requested-With' => 'XMLHttpRequest'])->assertOk();

        $this->get('/registrarUsuario_cliente')->assertSee('data-error-for="documento"', false);
    }

    /** @dataProvider missingPages */
    public function testStrayRoutesAnswerNotFound(string $method, string $uri)
    {
        $this->actingAs($this->createUser(self::ADMIN))->call($method, $uri)->assertStatus(404);
    }

    public function missingPages(): array
    {
        return [
            ['GET', '/users/create'], ['GET', '/parametro/create'], ['GET', '/usuario_cliente/create'],
            ['GET', '/encargado_muestra/create'], ['GET', '/resultado/create'], ['GET', '/resultadoBuscar'],
            ['GET', '/tomaMuestras/create'], ['GET', '/tomaMuestras/999999/edit'], ['GET', '/departamento/1'],
            ['PUT', '/users/112abc'],
        ];
    }

    /** @dataProvider searchRoutes */
    public function testWebSearchWithEmojisIsRejected(string $route)
    {
        $this->actingAs($this->createUser(self::ADMIN))
            ->get($route . '%F0%9F%92%A7', ['X-Requested-With' => 'XMLHttpRequest', 'Accept' => 'application/json'])
            ->assertStatus(422);
    }

    public function searchRoutes(): array
    {
        return [
            ['/buscarMuestra/'], ['/usuario_clienteBuscar/'], ['/encargado_muestraBuscar/'],
            ['/parametroBuscar/'], ['/usersBuscar/'], ['/resultadoBuscar/'],
        ];
    }
}
