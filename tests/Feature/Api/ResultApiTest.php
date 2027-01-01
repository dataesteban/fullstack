<?php

namespace Tests\Feature\Api;

use App\resultadoModel;
use Illuminate\Support\Facades\DB;
use Illuminate\Support\Facades\Schema;
use Tests\DatabaseTestCase;

class ResultApiTest extends DatabaseTestCase
{
    public function testServerCalculatesIrcaAndIgnoresClientValues()
    {
        $sampleId = $this->createSample();
        $user = $this->createUser(self::ADMINISTRATIVE);

        $response = $this->postJson('/api/resultados', [
            'id_muestra' => $sampleId, 'fecha_resultado' => '2026-12-31',
            'color' => '20', 'ecoli' => '0', 'ph' => '7,2', 'conductividad' => '1500',
            'resultado' => 'APTO', 'irca' => 0, 'idCliente' => 1, 'id_encargado' => 1,
        ], $this->loginAs($user));

        // Incumple color (6) de 32.5 puntos analizados
        $response->assertStatus(201)
            ->assertJsonPath('data.irca', 18.5)
            ->assertJsonPath('data.nivel_riesgo', 'medio')
            ->assertJsonPath('data.resultado', 'NO APTO')
            ->assertJsonPath('data.ph', '7.2')
            ->assertJsonPath('data.id_encargado', $user->id)
            ->assertJsonPath('data.alertas', ['Conductividad (in situ) fuera del límite aceptable.']);
        $clientId = DB::table('usuario_cliente')->where('documento', 900001)->value('idCliente');
        $this->assertEquals($clientId, $response->json('data.idCliente'));
    }

    public function testUpdateKeepsOmittedValuesAndRecalculates()
    {
        $headers = $this->loginAs($this->createUser(self::ADMINISTRATIVE));
        $id = $this->postJson('/api/resultados', [
            'id_muestra' => $this->createSample(), 'fecha_resultado' => '2026-12-31', 'color' => '20', 'ecoli' => '0',
        ], $headers)->json('data.id_resultado');

        $this->putJson("/api/resultados/$id", ['fecha_resultado' => '2026-12-31', 'color' => '10'], $headers)
            ->assertOk()
            ->assertJsonPath('data.ecoli', '0')
            ->assertJsonPath('data.resultado', 'APTO');
        $this->deleteJson("/api/resultados/$id", [], $headers)->assertStatus(204);
    }

    /** @dataProvider invalidInputs */
    public function testInvalidValuesAreRejected(array $values, string $field)
    {
        $input = $values + ['id_muestra' => $this->createSample(), 'fecha_resultado' => '2026-12-31'];

        $this->postJson('/api/resultados', $input, $this->loginAs($this->createUser(self::ADMIN)))
            ->assertStatus(422)
            ->assertJsonValidationErrors([$field], 'errores');
    }

    public function testAResultWithoutScoredParametersIsRejectedWithoutBlamingAField()
    {
        $input = ['id_muestra' => $this->createSample(), 'fecha_resultado' => '2026-12-31', 'conductividad' => '10'];

        $response = $this->postJson('/api/resultados', $input, $this->loginAs($this->createUser(self::ADMIN)));

        $response->assertStatus(422)
            ->assertJsonPath('mensaje', 'Registre al menos un parámetro que puntúe en el IRCA.')
            ->assertJsonMissing(['ubicacion' => 'body']);
    }

    public function invalidInputs(): array
    {
        return [
            'negativo' => [['color' => '-1'], 'color'],
            'texto' => [['ecoli' => 'mucho'], 'ecoli'],
            'muestra inexistente' => [['id_muestra' => 999999, 'ecoli' => '0'], 'id_muestra'],
        ];
    }

    public function testHistoricalResultIsReportedAsNotCalculated()
    {
        $id = DB::table('resultado')->insertGetId([
            'id_muestra' => $this->createSample(), 'idCliente' => 1, 'id_encargado' => 1,
            'conductividad' => '1', 'cloro' => '1', 'turbiedad' => '1', 'color' => '1',
            'coliformes' => '1', 'ecoli' => '1', 'resultado' => '1',
        ]);

        $this->getJson("/api/resultados/$id", $this->loginAs($this->createUser(self::ADMIN)))
            ->assertOk()
            ->assertJsonPath('data.irca', null)
            ->assertJsonPath('data.nivel_riesgo', 'sin calcular')
            ->assertJsonPath('data.resultado', 'sin calcular');
        $this->assertSame('1', resultadoModel::find($id)->resultado);
    }

    public function testExportDownloadsAnExcelFile()
    {
        $headers = $this->loginAs($this->createUser(self::ADMINISTRATIVE));
        $this->postJson('/api/resultados', [
            'id_muestra' => $this->createSample(), 'fecha_resultado' => '2026-12-31', 'ecoli' => '0',
        ], $headers);

        $response = $this->get('/api/resultados/excel', $headers);

        $response->assertOk();
        $zip = new \ZipArchive();
        $this->assertTrue($zip->open($response->baseResponse->getFile()->getPathname()));
        $sheet = simplexml_load_string($zip->getFromName('xl/worksheets/sheet1.xml'));
        $zip->close();
        $this->assertCount(2, $sheet->sheetData->row);
    }

    public function testMigrationLeavesTheResolutionLimits()
    {
        $limits = DB::table('parametros')->pluck(DB::raw("CONCAT(minimo, '-', maximo)"), 'nom_bd');

        $this->assertSame('0.3-2.0', $limits['cloro']);
        $this->assertSame('6.5-9.0', $limits['ph']);
        $this->assertSame('0-0', $limits['ecoli']);
        $this->assertTrue(Schema::hasColumns('resultado', ['ph', 'irca', 'nivel_riesgo']));
    }
}
