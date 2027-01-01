<?php

namespace Tests\Feature\Api;

use App\muestrasModel;
use App\Services\UserService;
use Illuminate\Database\QueryException;
use Illuminate\Support\Facades\DB;
use Illuminate\Support\Facades\Log;
use PDOException;
use Tests\DatabaseTestCase;

/** Formato único de error, orden de validación y pendientes de la API. */
class ErrorFormatApiTest extends DatabaseTestCase
{
    public function testValidationErrorsFollowTheAgreedShape()
    {
        $headers = $this->loginAs($this->createUser(self::ADMIN));
        $data = $this->sampleData(['documento' => 900777, 'NombreCompleto' => '']);

        $response = $this->postJson('/api/muestras', $data, $headers)->assertStatus(422);

        $body = $response->json();
        $this->assertSame(
            ['estado', 'codigo', 'mensaje', 'ruta', 'ubicacion', 'errores', 'idError'],
            array_keys($body)
        );
        $this->assertSame(422, $body['estado']);
        $this->assertSame('VALIDACION', $body['codigo']);
        $this->assertSame('POST /api/muestras', $body['ruta']);
        $this->assertSame('body', $body['ubicacion']);
        $this->assertSame(['NombreCompleto' => 'Este cliente es nuevo: escriba su nombre.'], $body['errores']);
        $this->assertRegExp('/^[0-9a-f]{6}$/', $body['idError']);
    }

    public function testEachFieldCarriesOnlyItsFirstMessage()
    {
        $headers = $this->loginAs($this->createUser(self::ADMIN));

        $errors = $this->postJson('/api/usuarios', ['password' => ['x']], $headers)->json('errores');

        $this->assertSame('El campo contraseña debe ser un solo valor.', $errors['password'] ?? null);
    }

    public function testLocationsAreValidatedInOrder()
    {
        $headers = $this->loginAs($this->createUser(self::ADMIN));
        $server = $this->transformHeadersToServerVars($headers + ['Content-Type' => 'text/plain', 'Accept' => 'application/json']);

        $this->call('PUT', '/api/muestras/abc', [], [], [], $server, 'hola')
            ->assertStatus(422)
            ->assertJsonPath('ubicacion', 'header');
        $this->putJson('/api/muestras/abc', [], $headers)->assertJsonPath('ubicacion', 'path');
        $this->getJson('/api/muestras?buscar[]=a', $headers)->assertJsonPath('ubicacion', 'query');
        $this->postJson('/api/muestras', [], $headers)->assertJsonPath('ubicacion', 'body');
    }

    /** @dataProvider rejectionsWithoutFields */
    public function testErrorsWithoutFieldsOmitLocationAndFields(
        string $method,
        string $uri,
        ?int $role,
        int $status,
        string $code
    ) {
        $headers = $role === null ? [] : $this->loginAs($this->createUser($role));

        $body = $this->json($method, $uri, [], $headers)->assertStatus($status)->json();

        $this->assertSame(['estado', 'codigo', 'mensaje', 'ruta', 'idError'], array_keys($body));
        $this->assertSame($code, $body['codigo']);
    }

    public function rejectionsWithoutFields(): array
    {
        return [
            'sin sesión' => ['GET', '/api/muestras', null, 401, 'NO_AUTENTICADO'],
            'sin permiso' => ['GET', '/api/usuarios', self::ADMINISTRATIVE, 403, 'SIN_PERMISO'],
            'no existe' => ['GET', '/api/clientes/999999', self::ADMIN, 404, 'NO_ENCONTRADO'],
            'método' => ['PATCH', '/api/muestras', self::ADMIN, 405, 'METODO_NO_PERMITIDO'],
        ];
    }

    public function testTheErrorIdIsWrittenToTheLog()
    {
        Log::spy();

        $errorId = $this->getJson('/api/muestras')->json('idError');

        Log::shouldHaveReceived('info')->withArgs(function ($message) use ($errorId) {
            return strpos($message, "idError $errorId GET /api/muestras -> 401") === 0;
        })->once();
    }

    public function testAnUnexpectedErrorIsGenericAndItsLogHidesSecrets()
    {
        $headers = $this->loginAs($this->createUser(self::ADMIN));
        // La base falla con los datos de la cuenta entre los valores de la consulta
        $failure = new QueryException(
            'insert into users (email, password) values (?, ?)',
            ['prueba-secreto@example.com', 'PRUEBA-secreta-999'],
            new PDOException('PRUEBA fallo de base')
        );
        $this->mock(UserService::class)->shouldReceive('save')->andThrow($failure);
        Log::spy();

        $response = $this->postJson('/api/usuarios', [
            'name' => 'PRUEBA', 'email' => 'prueba-secreto@example.com',
            'password' => 'PRUEBA-secreta-999', 'Tipo_usuario' => 2,
        ], $headers);

        $response->assertStatus(500)->assertJsonPath('codigo', 'ERROR_INTERNO');
        $this->assertStringNotContainsString('users', $response->getContent());
        Log::shouldHaveReceived('error')->withArgs(function ($message) {
            return strpos($message, 'prueba-secreto@example.com') === false
                && strpos($message, 'PRUEBA-secreta-999') === false
                && strpos($message, 'PRUEBA fallo de base') === false
                && strpos($message, 'SQL: insert into users') !== false;
        })->once();
    }

    /** @dataProvider emojiSearches */
    public function testSearchWithEmojisIsRejected(string $uri)
    {
        $headers = $this->loginAs($this->createUser(self::ADMIN));

        $this->getJson($uri . '?buscar=%F0%9F%92%A7', $headers)
            ->assertStatus(422)
            ->assertJsonPath('ubicacion', 'query')
            ->assertJsonValidationErrors(['buscar'], 'errores');
    }

    public function emojiSearches(): array
    {
        return [
            ['/api/departamentos'], ['/api/departamentos/1/municipios'], ['/api/muestras'], ['/api/clientes'],
        ];
    }

    public function testTextWithEmojisIsRejectedInItsField()
    {
        $headers = $this->loginAs($this->createUser(self::ADMIN));

        $this->postJson('/api/muestras', $this->sampleData(['direccion' => "PRUEBA \u{1F4A7}"]), $headers)
            ->assertStatus(422)
            ->assertJsonValidationErrors(['direccion'], 'errores');
    }

    public function testChangingAClientDocumentKeepsItsSamples()
    {
        $sampleId = $this->createSample();
        $headers = $this->loginAs($this->createUser(self::ADMIN));
        $clientId = DB::table('usuario_cliente')->where('documento', 900001)->value('idCliente');

        $this->putJson("/api/clientes/$clientId", ['documento' => 900002, 'NombreCompleto' => 'PRUEBA'], $headers)
            ->assertOk();

        $this->assertSame(900002, (int) muestrasModel::find($sampleId)->documento);
    }
}
