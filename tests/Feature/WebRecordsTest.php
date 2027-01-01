<?php

namespace Tests\Feature;

use App\ApiToken;
use App\resultadoModel;
use App\Services\ResultService;
use App\usuario_clienteModel;
use Illuminate\Support\Facades\DB;
use Tests\DatabaseTestCase;

/** Edición por id, registros inexistentes, borrados con referencias y tokens desde la web. */
class WebRecordsTest extends DatabaseTestCase
{
    private function signResult(int $sampleId, int $userId, array $values): resultadoModel
    {
        return app(ResultService::class)->create(
            $values + ['id_muestra' => $sampleId, 'fecha_resultado' => '2026-12-31'],
            $userId
        );
    }

    public function testEditingOneResultLeavesTheOtherResultsOfTheSampleAlone()
    {
        $user = $this->createUser(self::ADMINISTRATIVE);
        $sampleId = $this->createSample();
        $first = $this->signResult($sampleId, $user->id, ['cloro' => '1', 'color' => '40']);
        $second = $this->signResult($sampleId, $user->id, ['cloro' => '9', 'color' => '1']);
        $chlorineId = DB::table('parametros')->where('nom_bd', 'cloro')->value('id_parametro');

        $page = $this->actingAs($user)->get("/resultado/{$second->id_resultado}")->assertOk();

        $page->assertSee("resultadoUpdate/{$second->id_resultado}")
            ->assertDontSee("resultadoUpdate/{$first->id_resultado}");
        $this->assertSame(1, substr_count($page->getContent(), 'name="' . $chlorineId . '"'));
    }

    public function missingPages(): array
    {
        return [
            ['/resultado/999999'], ['/resultadoVerMas/999999'], ['/tomaMuestras/999999'],
            ['/vistaTomaMuestras/999999'], ['/users/999999'], ['/usuario_cliente/999999'],
            ['/parametro/999999'], ['/encargado_muestra/999999'],
        ];
    }

    /** @dataProvider missingPages */
    public function testMissingRecordAnswersNotFoundInSpanish(string $uri)
    {
        $this->actingAs($this->createUser(self::ADMIN))->get($uri)
            ->assertStatus(404)
            ->assertSee('No se encontró lo solicitado.');
    }

    public function testClientWithSamplesIsNotDeleted()
    {
        $this->createSample();
        $clientId = usuario_clienteModel::where('documento', 900001)->value('idCliente');
        $admin = $this->createUser(self::ADMIN);

        $this->actingAs($admin)->deleteJson("/usuario_cliente/$clientId")->assertStatus(409);
        $this->deleteJson("/api/clientes/$clientId", [], $this->loginAs($admin))->assertStatus(409);

        $this->assertNotNull(usuario_clienteModel::find($clientId));
    }

    public function testUserWhoSignedResultsIsNotDeleted()
    {
        $signer = $this->createUser(self::ADMINISTRATIVE);
        $this->signResult($this->createSample(), $signer->id, ['ecoli' => '0']);
        $admin = $this->createUser(self::ADMIN);

        $this->actingAs($admin)->deleteJson("/users/{$signer->id}")->assertStatus(409);
        $this->deleteJson("/api/usuarios/{$signer->id}", [], $this->loginAs($admin))->assertStatus(409);

        $this->assertNotNull($signer->fresh());
    }

    public function testPasswordChangeOnTheWebRevokesApiTokens()
    {
        $target = $this->createUser(self::ADMINISTRATIVE);
        $this->loginAs($target);
        $data = ['name' => $target->name, 'email' => $target->email, 'Tipo_usuario' => '2'];
        $admin = $this->createUser(self::ADMIN);

        $this->actingAs($admin)->put("/users/{$target->id}", $data)->assertRedirect('/users');
        $this->assertSame(1, ApiToken::where('user_id', $target->id)->count());

        $this->actingAs($admin)->put("/users/{$target->id}", $data + ['password' => 'PRUEBA-nueva-789']);
        $this->assertSame(0, ApiToken::where('user_id', $target->id)->count());
    }
}
