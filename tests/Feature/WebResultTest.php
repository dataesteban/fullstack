<?php

namespace Tests\Feature;

use App\resultadoModel;
use Illuminate\Support\Facades\DB;
use Tests\DatabaseTestCase;

class WebResultTest extends DatabaseTestCase
{
    public function testWebFormStoresTheCalculatedIrca()
    {
        $sampleId = $this->createSample();
        $ids = DB::table('parametros')->pluck('id_parametro', 'nom_bd');
        $user = $this->createUser(self::ADMINISTRATIVE);
        $this->actingAs($user)->get("/registro_resultado_muestra/$sampleId")->assertOk();

        $this->actingAs($user)->post('/v_resultadoStore', [
            'id_muestra' => $sampleId, 'fecha_rrecepcion' => '2026-12-31',
            $ids['ph'] => '7', $ids['ecoli'] => '0', 'resultado' => '1',
        ])->assertRedirect('/resultado');

        $result = resultadoModel::where('id_muestra', $sampleId)->firstOrFail();
        $this->assertSame('APTO', $result->resultado);
        $this->assertSame('sin riesgo', $result->nivel_riesgo);
        $this->actingAs($user)->get("/resultadoVerMas/$sampleId")->assertOk()->assertSee('sin riesgo');
        $this->actingAs($user)->get("/resultado/{$result->id_resultado}")->assertOk();
        $this->actingAs($user)->get('/resultado-list-excel')->assertOk();
    }

    public function testWebFormRejectsAResultWithoutScoredParameters()
    {
        $sampleId = $this->createSample();
        $ids = DB::table('parametros')->pluck('id_parametro', 'nom_bd');

        $this->actingAs($this->createUser(self::ADMINISTRATIVE))->post('/v_resultadoStore', [
            'id_muestra' => $sampleId, 'fecha_rrecepcion' => '2026-12-31', $ids['conductividad'] => '2000',
        ])->assertSessionHasErrors('general');

        $this->assertFalse(resultadoModel::where('id_muestra', $sampleId)->exists());
    }

    public function testWebDoesNotDeleteASampleWithResults()
    {
        $sampleId = $this->createSample();
        $admin = $this->createUser(self::ADMIN);
        app(\App\Services\ResultService::class)->create(
            ['id_muestra' => $sampleId, 'fecha_resultado' => '2026-12-31', 'ecoli' => '0'],
            $admin->id
        );

        $this->actingAs($admin)->deleteJson("/tomaMuestras/$sampleId")->assertStatus(409);
    }
}
