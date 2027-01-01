<?php

namespace Tests\Feature\Api;

use App\muestrasModel;
use App\usuario_clienteModel;
use Tests\DatabaseTestCase;

class SampleApiTest extends DatabaseTestCase
{
    public function testAdministratorCreatesASampleAndItsClient()
    {
        $headers = $this->loginAs($this->createUser(self::ADMIN));

        $this->postJson('/api/muestras', $this->sampleData(), $headers)->assertStatus(201);

        $this->assertSame('PRUEBA Cliente', usuario_clienteModel::where('documento', 900001)->value('NombreCompleto'));
        $this->getJson('/api/muestras?buscar=PRUEBA Cliente', $headers)
            ->assertOk()
            ->assertJsonCount(1, 'data');
    }

    public function testAdministrativeCanEditASample()
    {
        $id = $this->createSample();
        $headers = $this->loginAs($this->createUser(self::ADMINISTRATIVE));

        $this->putJson("/api/muestras/$id", $this->sampleData(['punto_muestreo' => 'PRUEBA otro']), $headers)
            ->assertOk()
            ->assertJsonPath('data.punto_muestreo', 'PRUEBA otro');
    }

    public function testMunicipalityMustBelongToTheDepartment()
    {
        $headers = $this->loginAs($this->createUser(self::ADMIN));

        // El municipio 1 es de Antioquia (departamento 1)
        $this->postJson('/api/muestras', $this->sampleData(['id_departamento' => 2]), $headers)
            ->assertStatus(422)
            ->assertJsonValidationErrors(['id_municipio'], 'errores');
    }

    public function testSampleWithResultsCannotBeDeleted()
    {
        $id = $this->createSample();
        $headers = $this->loginAs($this->createUser(self::ADMIN));
        $this->postJson('/api/resultados', [
            'id_muestra' => $id, 'fecha_resultado' => '2026-12-31', 'ecoli' => '0',
        ], $headers)->assertStatus(201);

        $this->deleteJson("/api/muestras/$id", [], $headers)->assertStatus(409);

        $this->assertNotNull(muestrasModel::find($id));
    }

    public function testSampleWithoutResultsIsDeleted()
    {
        $id = $this->createSample();

        $this->deleteJson("/api/muestras/$id", [], $this->loginAs($this->createUser(self::ADMIN)))->assertStatus(204);

        $this->assertNull(muestrasModel::find($id));
    }

    public function testMissingRecordAnswersInSpanishWithoutInternals()
    {
        $headers = $this->loginAs($this->createUser(self::ADMIN));

        $this->getJson('/api/muestras/999999', $headers)
            ->assertStatus(404)
            ->assertJsonPath('codigo', 'NO_ENCONTRADO')
            ->assertJsonPath('mensaje', 'No se encontró lo solicitado.');
    }
}
