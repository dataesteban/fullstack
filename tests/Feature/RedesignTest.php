<?php

namespace Tests\Feature;

use App\Irca\Measurements;
use App\resultadoModel;
use App\Reports\ResultPdf;
use App\Services\ResultService;
use Illuminate\Support\Carbon;
use Illuminate\Support\Facades\DB;
use Tests\DatabaseTestCase;

/** IRCA en vivo, tablero, informe PDF, recursos locales y pendientes de la revisión de H3a. */
class RedesignTest extends DatabaseTestCase
{
    private const AJAX = ['X-Requested-With' => 'XMLHttpRequest', 'Accept' => 'application/json'];

    public function testThePreviewGivesTheSameIrcaThatIsSavedAndStoresNothing()
    {
        $ids = $this->parameterIds();
        $values = [$ids['turbiedad'] => '6,8', $ids['cloro'] => '1', $ids['ecoli'] => '0'];

        $response = $this->actingAs($this->createUser(self::ADMINISTRATIVE))
            ->postJson('/resultado/vista-previa', $values)
            ->assertOk()
            ->assertJson(['irca' => 27.3, 'nivel' => 'medio', 'veredicto' => 'NO APTO'])
            ->assertJsonPath("filas.{$ids['turbiedad']}.estado", 'failed')
            ->assertJsonPath("filas.{$ids['cloro']}.estado", 'met')
            ->assertJsonPath("filas.{$ids['color']}.estado", 'empty');

        $this->assertStringContainsString('27,3', $response->json('resumen'));
        $this->assertStringContainsString('No apta para consumo', $response->json('resumen'));
        $this->assertSame(0, resultadoModel::count());
    }

    public function testThePreviewFlagsWhatIsNotANumberAndIgnoresIt()
    {
        $ids = $this->parameterIds();

        $this->actingAs($this->createUser(self::ADMINISTRATIVE))
            ->postJson('/resultado/vista-previa', [$ids['cloro'] => 'mucho', $ids['ecoli'] => '0'])
            ->assertOk()
            ->assertJson(['irca' => null, 'veredicto' => null])
            ->assertJsonPath("filas.{$ids['cloro']}.estado", 'invalid');
    }

    public function testThePreviewExplainsABrokenParameter()
    {
        DB::table('parametros')->where('nom_bd', 'cloro')->update(['maximo' => 'dos']);

        $this->actingAs($this->createUser(self::ADMINISTRATIVE))
            ->postJson('/resultado/vista-previa', [$this->parameterIds()['ecoli'] => '0'])
            ->assertStatus(409)
            ->assertJsonStructure(['error']);
    }

    public function testTheResultFormDoesNotAskForTheVerdict()
    {
        $sampleId = $this->createSample();

        $this->actingAs($this->createUser(self::ADMINISTRATIVE))->get("/registro_resultado_muestra/$sampleId")
            ->assertOk()
            ->assertDontSee('name="resultado"', false)
            ->assertDontSee('name="irca"', false)
            ->assertSee('data-preview-url=', false);
    }

    public function testDashboardCountsPendingAnalyzedAndUnsuitableSamples()
    {
        $user = $this->createUser(self::ADMINISTRATIVE);
        $this->createSample();
        $suitable = $this->createSample();
        $unsuitable = $this->createSample();
        $historic = $this->createSample();
        $this->sign($suitable, $user->id, ['ecoli' => '0']);
        $this->sign($unsuitable, $user->id, ['ecoli' => '9']);
        $old = $this->sign($historic, $user->id, ['ecoli' => '9']);
        DB::table('resultado')->where('id_resultado', $old->id_resultado)->update(['irca' => null]);

        $page = $this->actingAs($user)->get('/home')->assertOk();

        $this->assertSame(1, $page->viewData('pendingCount'));
        $this->assertSame(3, $page->viewData('analyzedCount'));
        $this->assertSame(1, $page->viewData('unsuitableCount'));
        $page->assertSee('tomaMuestras?estado=pendientes', false);

        $rows = collect($this->get('/buscarMuestra/-', self::AJAX)->json())->keyBy('id_muestra');
        $this->assertFalse($rows[$historic]['no_apta']);
        $this->assertSame('Sin calcular', $rows[$historic]['nivel']['label']);
    }

    public function testTheLatestResultDecidesTheStateOfASample()
    {
        $user = $this->createUser(self::ADMINISTRATIVE);
        $sampleId = $this->createSample();
        $this->sign($sampleId, $user->id, ['ecoli' => '9']);
        $this->sign($sampleId, $user->id, ['ecoli' => '0']);

        $this->assertSame(0, $this->actingAs($user)->get('/home')->viewData('unsuitableCount'));
    }

    public function testThePdfReportIsDownloadedWithTheAgreedName()
    {
        Carbon::setTestNow(Carbon::parse('2026-12-31 21:11:00', 'UTC'));
        $user = $this->createUser(self::ADMINISTRATIVE);
        $result = $this->sign($this->createSample(), $user->id, ['ecoli' => '9']);

        $response = $this->actingAs($user)->get("/resultado/{$result->id_resultado}/informe")->assertOk();

        $response->assertHeader('Content-Type', 'application/pdf')->assertHeader(
            'Content-Disposition',
            "attachment; filename=\"resultado-{$result->id_resultado}-20261231-1611.pdf\""
        );
        $this->assertStringStartsWith('%PDF-', $response->getContent());
        Carbon::setTestNow();
    }

    public function testThePdfReportCarriesResultSampleClientAndGenerationDate()
    {
        $user = $this->createUser(self::ADMINISTRATIVE);
        $sampleId = $this->createSample(['punto_muestreo' => 'PRUEBA tanque']);
        $result = $this->sign($sampleId, $user->id, ['ecoli' => '9']);

        $html = app(ResultPdf::class)->renderHtml($result, Carbon::parse('2026-12-31 16:11', 'America/Bogota'));

        foreach (['100 % IRCA', 'No apta para consumo', 'PRUEBA tanque', 'PRUEBA Cliente', '31/12/2026 a las 16:11'] as $text) {
            $this->assertStringContainsString($text, $html);
        }
    }

    public function testMissingReportAnswersNotFound()
    {
        $this->actingAs($this->createUser(self::ADMIN))->get('/resultado/999999/informe')->assertStatus(404);
    }

    /** @dataProvider pages */
    public function testPagesAskNothingFromTheInternet(string $uri)
    {
        $this->createSample();

        $html = $this->actingAs($this->createUser(self::ADMIN))->get($uri)->assertOk()->getContent();

        preg_match_all('/(?:src|href|action|data-[a-z-]*url|data-source)="(https?:[^"]*)"/', $html, $matches);
        foreach ($matches[1] as $url) {
            $this->assertStringStartsWith(url('/'), $url);
        }
    }

    public function pages(): array
    {
        return [['/home'], ['/tomaMuestras'], ['/tomaMuestraAgregar'], ['/users'], ['/resultado']];
    }

    public function testFrontCodeHasNoFixedServerAddress()
    {
        $files = array_merge(glob(resource_path('js/{,*/}*.js'), GLOB_BRACE), [public_path('js/app.js')]);

        foreach ($files as $file) {
            $this->assertStringNotContainsString('127.0.0.1', file_get_contents($file), $file);
        }
    }

    public function testAnEmojiInAResultValueIsReportedUnderItsField()
    {
        $sampleId = $this->createSample();
        $chlorineId = (string) $this->parameterIds()['cloro'];

        $this->actingAs($this->createUser(self::ADMINISTRATIVE))->from('/home')->post('/v_resultadoStore', [
            'id_muestra' => $sampleId, 'fecha_rrecepcion' => '2026-12-31', $chlorineId => '💧',
        ]);

        // assertSessionHasErrors toma una clave numérica como posición de lista
        $this->assertSame(
            'El campo cloro residual no admite emojis ni símbolos especiales.',
            session('errors')->first($chlorineId)
        );
    }

    public function alteredForms(): array
    {
        return [
            'muestra' => ['/tomaMuestraAgregar', '/tomaMuestras', ['documento' => ['1'], 'punto_muestreo' => ['a']]],
            'usuario' => ['/registrarUsers', '/register', ['name' => ['a'], 'Tipo_usuario' => '2']],
            'correo' => ['/contactoForm/{muestra}', '/sendbasicemail', ['name' => ['a'], 'email' => ['b']]],
        ];
    }

    /** @dataProvider alteredForms */
    public function testAlteredRequestsWithListsDoNotBreakTheReturningForm(string $form, string $uri, array $data)
    {
        $form = str_replace('{muestra}', (string) $this->createSample(), $form);

        $this->actingAs($this->createUser(self::ADMIN))->from($form)->followingRedirects()
            ->post($uri, $data)
            ->assertOk();
    }

    public function testAListInTheLoginDoesNotBreakTheReturningForm()
    {
        $this->from('/login')->followingRedirects()
            ->post('/login', ['email' => ['a'], 'password' => 'x'])
            ->assertOk();
    }

    public function testAnEmptySampleFormDoesNotClaimTheClientIsNew()
    {
        $admin = $this->createUser(self::ADMIN);

        foreach (['', 'abc'] as $document) {
            $this->actingAs($admin)->post('/tomaMuestras', ['documento' => $document])
                ->assertSessionHasErrors('documento')
                ->assertSessionDoesntHaveErrors('NombreCompleto');
        }
    }

    /** @dataProvider modules */
    public function testAMissingRecordIsNotFoundEvenWithInvalidData(string $module)
    {
        $this->putJson("/api/$module/999999", [], $this->loginAs($this->createUser(self::ADMIN)))
            ->assertStatus(404);
    }

    public function modules(): array
    {
        return [['clientes'], ['encargados'], ['parametros'], ['usuarios']];
    }

    public function testRecordsSavedInTheBackgroundAnswerJson()
    {
        $this->actingAs($this->createUser(self::ADMIN))
            ->postJson('/usuario_cliente', ['documento' => 900777, 'NombreCompleto' => 'PRUEBA Ventana'])
            ->assertOk()
            ->assertJson(['message' => 'Los cambios se guardaron.'])
            ->assertSessionMissing('status');
    }

    public function testUserListTellsWhatTheSecondaryAdministratorCanDo()
    {
        $admin = $this->createUser(self::ADMIN);
        $secondary = $this->createUser(self::SECONDARY_ADMIN);

        $rows = collect($this->actingAs($secondary)->get('/usersBuscar/-', self::AJAX)->json())->keyBy('id');

        $this->assertFalse($rows[$admin->id]['puede_gestionar']);
        $this->assertTrue($rows[$secondary->id]['es_propio']);
        $this->assertArrayNotHasKey('password', $rows[$admin->id]);
    }

    private function sign(int $sampleId, int $userId, array $values): resultadoModel
    {
        return app(ResultService::class)->create(
            $values + ['id_muestra' => $sampleId, 'fecha_resultado' => '2026-12-31'],
            $userId
        );
    }

    private function parameterIds(): array
    {
        return DB::table('parametros')->whereIn('nom_bd', Measurements::KEYS)->pluck('id_parametro', 'nom_bd')->all();
    }
}
