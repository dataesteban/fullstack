<?php

namespace Tests\Feature;

use App\resultadoModel;
use Illuminate\Support\Facades\DB;
use Tests\DatabaseTestCase;

class ParameterValidationTest extends DatabaseTestCase
{
    private function chlorine(array $overrides): array
    {
        return $overrides + [
            'Nom_parametro' => 'Cloro residual libre (in situ)', 'Unidad_medida' => 'mg/L',
            'metodo' => 'Fotometrico', 'minimo' => '0.3', 'maximo' => '2.0',
        ];
    }

    public function invalidLimits(): array
    {
        return [
            'máximo texto' => [['maximo' => 'dos']],
            'mínimo vacío' => [['minimo' => '']],
            'mínimo mayor que máximo' => [['minimo' => '3']],
            'lista' => [['maximo' => ['2']]],
        ];
    }

    /** @dataProvider invalidLimits */
    public function testWebRejectsInvalidLimits(array $overrides)
    {
        $id = DB::table('parametros')->where('nom_bd', 'cloro')->value('id_parametro');
        $admin = $this->createUser(self::ADMIN);

        $this->actingAs($admin)->putJson("/parametro/$id", $this->chlorine($overrides))->assertStatus(422);
        $this->actingAs($admin)->postJson('/parametro', $this->chlorine($overrides))->assertStatus(422);

        $this->assertSame('2.0', DB::table('parametros')->where('id_parametro', $id)->value('maximo'));
        $this->assertSame(1, DB::table('parametros')->where('Nom_parametro', 'like', 'Cloro%')->count());
    }

    public function testWebStoresDecimalCommaAsPoint()
    {
        $id = DB::table('parametros')->where('nom_bd', 'cloro')->value('id_parametro');

        $this->actingAs($this->createUser(self::ADMIN))
            ->put("/parametro/$id", $this->chlorine(['maximo' => '1,5']))
            ->assertRedirect('/parametro');

        $this->assertSame('1.5', DB::table('parametros')->where('id_parametro', $id)->value('maximo'));
    }

    public function brokenParameters(): array
    {
        return [
            'límite texto' => [['maximo' => 'dos']],
            'límite vacío' => [['minimo' => '']],
            'límites cruzados' => [['minimo' => '5', 'maximo' => '1']],
            'puntaje negativo' => [['puntaje_irca' => -1]],
        ];
    }

    /** @dataProvider brokenParameters */
    public function testCalculationFailsClosedWithABrokenParameter(array $columns)
    {
        DB::table('parametros')->where('nom_bd', 'cloro')->update($columns);
        $sampleId = $this->createSample();

        $this->postJson('/api/resultados', [
            'id_muestra' => $sampleId, 'fecha_resultado' => '2026-12-31', 'cloro' => '500',
        ], $this->loginAs($this->createUser(self::ADMINISTRATIVE)))
            ->assertStatus(409)
            ->assertJsonPath('codigo', 'CONFLICTO');

        $this->assertFalse(resultadoModel::where('id_muestra', $sampleId)->exists());
    }

    public function testResultsCanStillBeReadWithABrokenParameter()
    {
        $headers = $this->loginAs($this->createUser(self::ADMINISTRATIVE));
        $sampleId = $this->createSample();
        $id = $this->postJson('/api/resultados', [
            'id_muestra' => $sampleId, 'fecha_resultado' => '2026-12-31', 'ecoli' => '0',
        ], $headers)->json('data.id_resultado');
        DB::table('parametros')->where('nom_bd', 'cloro')->update(['maximo' => 'dos']);

        $this->getJson("/api/resultados/$id", $headers)->assertOk()->assertJsonCount(1, 'data.alertas');
        $this->actingAs($this->createUser(self::ADMIN))->get("/resultadoVerMas/$sampleId")->assertOk();
    }

    public function testResolutionParametersCannotBeDeleted()
    {
        $id = DB::table('parametros')->where('nom_bd', 'ecoli')->value('id_parametro');
        $admin = $this->createUser(self::ADMIN);

        $this->actingAs($admin)->deleteJson("/parametro/$id")->assertStatus(409);
        $this->deleteJson("/api/parametros/$id", [], $this->loginAs($admin))->assertStatus(409);

        $this->assertTrue(DB::table('parametros')->where('id_parametro', $id)->exists());
        // El motivo lo muestra el módulo de avisos (app.js): la página solo declara a dónde se elimina
        $this->actingAs($admin)->get('/parametro')->assertOk()->assertSee('data-delete-url=', false);
    }

    public function testOtherParametersCanStillBeDeleted()
    {
        $id = DB::table('parametros')->where('nom_bd', 'conductividad')->value('id_parametro');

        $this->actingAs($this->createUser(self::ADMIN))->deleteJson("/parametro/$id")->assertOk();

        $this->assertFalse(DB::table('parametros')->where('id_parametro', $id)->exists());
    }

    public function lockedFields(): array
    {
        return [
            'otro puntaje' => ['puntaje_irca', 1], 'sin puntaje' => ['puntaje_irca', null],
            'otro nom_bd' => ['nom_bd', 'color'], 'sin nom_bd' => ['nom_bd', null],
        ];
    }

    /** @dataProvider lockedFields */
    public function testScoreAndKeyOfResolutionParametersCannotChange(string $field, $value)
    {
        $before = (array) DB::table('parametros')->where('nom_bd', 'cloro')->first();
        $id = $before['id_parametro'];
        $data = $this->chlorine([$field => $value]);
        $admin = $this->createUser(self::ADMIN);

        $this->putJson("/api/parametros/$id", $data, $this->loginAs($admin))->assertStatus(422);
        $this->actingAs($admin)->putJson("/parametro/$id", $data)->assertStatus(422);

        $this->assertSame($before, (array) DB::table('parametros')->where('id_parametro', $id)->first());
    }

    public function testResolutionParameterAcceptsNewLimitsWithTheSameScoreAndKey()
    {
        $id = DB::table('parametros')->where('nom_bd', 'cloro')->value('id_parametro');
        $data = $this->chlorine(['nom_bd' => 'cloro', 'puntaje_irca' => '15', 'maximo' => '1.8']);

        $this->putJson("/api/parametros/$id", $data, $this->loginAs($this->createUser(self::ADMIN)))
            ->assertOk()
            ->assertJsonPath('data.maximo', '1.8');
    }

    public function testCalculationFailsClosedWhenTheParameterRowIsMissing()
    {
        // Así lo borra el escritorio: directamente en la base
        DB::table('parametros')->where('nom_bd', 'ecoli')->delete();
        $sampleId = $this->createSample();
        $headers = $this->loginAs($this->createUser(self::ADMINISTRATIVE));
        $data = ['id_muestra' => $sampleId, 'fecha_resultado' => '2026-12-31', 'color' => '1'];

        $this->postJson('/api/resultados', $data + ['ecoli' => '50'], $headers)
            ->assertStatus(409)
            ->assertJsonPath('codigo', 'CONFLICTO');
        $this->assertFalse(resultadoModel::where('id_muestra', $sampleId)->exists());

        $this->postJson('/api/resultados', $data, $headers)->assertStatus(201);
    }
}
