<?php

namespace Tests\Feature\Api;

use Illuminate\Support\Facades\DB;
use Illuminate\Support\Str;
use App\usuario_clienteModel;
use Tests\DatabaseTestCase;

class SampleSubmissionKeyApiTest extends DatabaseTestCase
{
    public function testRetryingWithTheSameKeyReturnsTheSampleAlreadyCreated()
    {
        $headers = $this->keyHeaders(Str::uuid()->toString());
        $before = $this->countSamples();

        $first = $this->postJson('/api/muestras', $this->sampleData(), $headers)->assertStatus(201);
        $retry = $this->postJson('/api/muestras', array_reverse($this->sampleData()), $headers)->assertStatus(200);

        $this->assertSame($first->json('data.id_muestra'), $retry->json('data.id_muestra'));
        $this->assertSame($before + 1, $this->countSamples());
    }

    public function testTheSameKeyWithOtherDataIsAConflict()
    {
        $headers = $this->keyHeaders(Str::uuid()->toString());
        $this->postJson('/api/muestras', $this->sampleData(), $headers)->assertStatus(201);

        $this->postJson('/api/muestras', $this->sampleData(['punto_muestreo' => 'PRUEBA otro']), $headers)
            ->assertStatus(409)
            ->assertJsonPath('codigo', 'CONFLICTO');
    }

    public function testTheKeyBelongsToEachUser()
    {
        $key = Str::uuid()->toString();
        $first = $this->postJson('/api/muestras', $this->sampleData(), $this->keyHeaders($key))->assertStatus(201);

        $second = $this->postJson('/api/muestras', $this->sampleData(), $this->keyHeaders($key))->assertStatus(201);

        $this->assertNotSame($first->json('data.id_muestra'), $second->json('data.id_muestra'));
    }

    public function testADeletedSampleIsNotCreatedAgain()
    {
        $headers = $this->keyHeaders(Str::uuid()->toString());
        $id = $this->postJson('/api/muestras', $this->sampleData(), $headers)->json('data.id_muestra');
        $this->deleteJson("/api/muestras/$id", [], $headers)->assertStatus(204);
        $before = $this->countSamples();

        $response = $this->postJson('/api/muestras', $this->sampleData(), $headers)->assertStatus(409);

        $this->assertStringContainsString('ya se eliminó', $response->json('mensaje'));
        $this->assertSame($before, $this->countSamples());
    }

    /** @dataProvider invalidKeys */
    public function testAnInvalidKeyIsRejected(string $key)
    {
        $before = $this->countSamples();

        $this->postJson('/api/muestras', $this->sampleData(), $this->keyHeaders($key))
            ->assertStatus(422)
            ->assertJsonPath('ubicacion', 'header')
            ->assertJsonValidationErrors(['X-Clave-Envio'], 'errores');
        $this->assertSame($before, $this->countSamples());
    }

    public function invalidKeys(): array
    {
        return [['123'], ['']];
    }

    public function testWithoutTheHeaderEveryRequestCreatesASample()
    {
        $headers = $this->loginAs($this->createUser(self::ADMIN));
        $before = $this->countSamples();

        $this->postJson('/api/muestras', $this->sampleData(), $headers)->assertStatus(201);
        $this->postJson('/api/muestras', $this->sampleData(), $headers)->assertStatus(201);

        $this->assertSame($before + 2, $this->countSamples());
    }

    private function keyHeaders(string $key): array
    {
        return $this->loginAs($this->createUser(self::ADMIN)) + ['X-Clave-Envio' => $key];
    }

    private function countSamples(): int
    {
        return DB::table('muestra')->count();
    }

    public function testAClientCreatedMeanwhileByAnotherRequestIsUsed()
    {
        // Simula la otra petición: el cliente aparece entre la consulta y la inserción
        usuario_clienteModel::creating(function (usuario_clienteModel $client) {
            DB::table('usuario_cliente')->insert($client->getAttributes());
        });

        $this->postJson('/api/muestras', $this->sampleData(), $this->loginAs($this->createUser(self::ADMIN)))
            ->assertStatus(201);

        $this->assertSame(1, DB::table('usuario_cliente')->where('documento', 900001)->count());
    }
}
