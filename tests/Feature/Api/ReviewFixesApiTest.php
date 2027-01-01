<?php

namespace Tests\Feature\Api;

use App\Exceptions\ErrorLogger;
use Illuminate\Database\QueryException;
use Illuminate\Support\Facades\DB;
use Illuminate\Support\Facades\Log;
use PDOException;
use Tests\DatabaseTestCase;

/** Orden de validación, JSON mal formado, largos, nombres de campo y clientes desde una muestra. */
class ReviewFixesApiTest extends DatabaseTestCase
{
    /** @dataProvider catalogs */
    public function testCatalogUpdatesValidateBeforeLookingForTheRecord(string $module)
    {
        $headers = $this->loginAs($this->createUser(self::ADMIN));
        $server = $this->transformHeadersToServerVars(
            $headers + ['Content-Type' => 'text/plain', 'Accept' => 'application/json']
        );

        $this->call('PUT', "/api/$module/999999", [], [], [], $server, 'hola')
            ->assertStatus(422)
            ->assertJsonPath('ubicacion', 'header');
        $this->putJson("/api/$module/abc", ['x' => 1], $headers)
            ->assertStatus(422)
            ->assertJsonPath('ubicacion', 'path');
    }

    public function catalogs(): array
    {
        return [['clientes'], ['encargados'], ['parametros']];
    }

    public function testMalformedJsonIsReportedAsSuch()
    {
        $headers = $this->loginAs($this->createUser(self::ADMIN));
        $server = $this->transformHeadersToServerVars(
            $headers + ['Content-Type' => 'application/json', 'Accept' => 'application/json']
        );

        $body = $this->call('POST', '/api/muestras', [], [], [], $server, '{"documento": ')
            ->assertStatus(422)
            ->json();

        $this->assertSame(['estado', 'codigo', 'mensaje', 'ruta', 'ubicacion', 'idError'], array_keys($body));
        $this->assertSame('El cuerpo no es un JSON válido', $body['mensaje']);
        $this->assertSame('body', $body['ubicacion']);
    }

    /** @dataProvider coordinates */
    public function testOverlongCoordinatesAreRejected(string $field)
    {
        $data = $this->sampleData([$field => '1.' . str_repeat('0', 150)]);

        $this->postJson('/api/muestras', $data, $this->loginAs($this->createUser(self::ADMIN)))
            ->assertStatus(422)
            ->assertJsonPath("errores.$field", "El campo $field admite máximo 20 caracteres.");
    }

    public function coordinates(): array
    {
        return [['longitud'], ['latitud'], ['altitud']];
    }

    public function testMessagesUseReadableFieldNames()
    {
        $headers = $this->loginAs($this->createUser(self::ADMIN));

        $errors = $this->postJson('/api/muestras', [], $headers)->json('errores');

        $this->assertSame('El campo fecha de recepción es obligatorio.', $errors['fecha_rrecepcion']);
        $this->assertSame('El campo municipio es obligatorio.', $errors['id_municipio']);
        $this->getJson('/api/departamentos/abc/municipios', $headers)
            ->assertJsonPath('errores.departmentId', 'El campo departamento debe ser un número entero.');
    }

    public function testASampleNeverRenamesAnExistingClient()
    {
        $sampleId = $this->createSample();
        $this->createSample(['documento' => 900002, 'NombreCompleto' => 'PRUEBA Victima']);
        $headers = $this->loginAs($this->createUser(self::ADMINISTRATIVE));
        $data = $this->sampleData(['documento' => 900002, 'NombreCompleto' => 'PRUEBA Otro nombre']);

        $this->putJson("/api/muestras/$sampleId", $data, $headers)->assertOk();
        $this->postJson('/api/muestras', $data, $this->loginAs($this->createUser(self::ADMIN)))
            ->assertStatus(201);

        $this->assertSame('PRUEBA Victima', $this->findClientName(900002));
    }

    public function testEditingASampleToAnUnknownDocumentAsksForTheName()
    {
        $sampleId = $this->createSample();
        $headers = $this->loginAs($this->createUser(self::ADMINISTRATIVE));
        $data = $this->sampleData(['documento' => 900003, 'NombreCompleto' => '']);

        $this->putJson("/api/muestras/$sampleId", $data, $headers)
            ->assertStatus(422)
            ->assertJsonValidationErrors(['NombreCompleto'], 'errores');
        $this->putJson("/api/muestras/$sampleId", ['NombreCompleto' => 'PRUEBA Nuevo'] + $data, $headers)
            ->assertOk();

        $this->assertSame('PRUEBA Nuevo', $this->findClientName(900003));
    }

    public function testDatabaseMessagesWithValuesAreNotLogged()
    {
        $driverError = new PDOException("Incorrect integer value: 'PRUEBA-valor-enviado'");
        $driverError->errorInfo = ['HY000', 1366, "Incorrect integer value: 'PRUEBA-valor-enviado'"];
        Log::spy();

        app(ErrorLogger::class)->log(
            new QueryException('select ?', ['PRUEBA-valor-enviado'], $driverError),
            'PRUEBA',
            true
        );

        Log::shouldHaveReceived('error')->withArgs(function ($message) {
            return strpos($message, 'PRUEBA-valor-enviado') === false
                && strpos($message, 'SQLSTATE HY000 código 1366') !== false;
        })->once();
    }

    private function findClientName(int $documentNumber): ?string
    {
        return DB::table('usuario_cliente')->where('documento', $documentNumber)->value('NombreCompleto');
    }
}
