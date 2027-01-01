<?php

namespace Tests\Feature;

use App\Presenters\Notice;
use Illuminate\Support\Facades\DB;
use Illuminate\Support\Facades\Route;
use Tests\DatabaseTestCase;

/** Hallazgos de la revisión H3b, ronda 1, que se comprueban en el servidor. Los de navegador: h3b_ronda2.py. */
class ReviewRedesignTest extends DatabaseTestCase
{
    public function errorPages(): array
    {
        return [
            'método no permitido' => ['get', '/logout', 405, 'Esa dirección no admite esta acción.'],
            'ruta de guardar abierta como página' => ['get', '/v_resultadoStore', 405, 'Esa dirección no admite'],
            'registro cerrado' => ['get', '/register', 405, 'Esa dirección no admite'],
        ];
    }

    /** @dataProvider errorPages */
    public function testErrorPagesAreInSpanishAndWithoutTraceInDebugMode(string $method, string $uri, int $status, string $text)
    {
        config(['app.debug' => true]);

        $this->$method($uri)->assertStatus($status)->assertSee($text)->assertDontSee('vendor');
    }

    public function testATooLargeRequestHasItsOwnPage()
    {
        config(['app.debug' => true]);

        $this->call('POST', '/sendbasicemail', [], [], [], ['CONTENT_LENGTH' => 64 * 1024 * 1024])
            ->assertStatus(413)
            ->assertSee('El archivo o los datos pesan demasiado.')
            ->assertDontSee('vendor');
    }

    public function testTheTooManyRequestsPageIsInSpanish()
    {
        config(['app.debug' => true]);
        Route::get('/prueba-limite', function () {
            abort(429);
        });

        $this->get('/prueba-limite')->assertStatus(429)->assertSee('Demasiados intentos.')->assertDontSee('vendor');
    }

    public function testPasswordRecoveryIsClosedAndTheLoginSaysWhatToDo()
    {
        $this->get('/password/reset')->assertStatus(404);
        $this->post('/password/email', ['email' => 'a@example.com'])->assertStatus(404);
        $this->get('/login')->assertSee('¿Olvidó su contraseña? Pida a un administrador que la cambie.');
    }

    public function testANegativeValueIsExplainedAndHidesTheIrca()
    {
        $ids = DB::table('parametros')->whereIn('nom_bd', ['turbiedad', 'ecoli'])->pluck('id_parametro', 'nom_bd');

        $response = $this->actingAs($this->createUser(self::ADMINISTRATIVE))
            ->postJson('/resultado/vista-previa', [$ids['turbiedad'] => '-5', $ids['ecoli'] => '0'])
            ->assertOk()
            ->assertJson(['irca' => null, 'nivel' => null, 'veredicto' => null]);

        $this->assertStringContainsString('Corrija los valores marcados', $response->json('resumen'));
        $this->assertStringNotContainsString('IRCA', $response->json('resumen'));
        $this->assertStringContainsString(
            'Escriba un número mayor o igual a 0',
            $response->json("filas.{$ids['turbiedad']}.cumple")
        );
    }

    public function testSigningInFromThePageAnswersWhereToGo()
    {
        $user = $this->createUser(self::ADMIN);

        $this->postJson('/login', ['email' => $user->email, 'password' => self::PASSWORD])
            ->assertOk()
            ->assertJson(['redirect' => url('/home')])
            ->assertCookie('h2o_signed_in');
    }

    public function testAnEndedSessionIsExplainedOnlyIfThereWasOne()
    {
        $this->get('/home')->assertRedirect('/login')->assertSessionMissing('sessionEnded');

        $this->withCookie('h2o_signed_in', '1')->get('/home')
            ->assertRedirect('/login')
            ->assertSessionHas('sessionEnded', Notice::SESSION)
            ->assertCookieExpired('h2o_signed_in');
    }

    public function testLoggingOutForgetsThatThereWasASession()
    {
        $this->actingAs($this->createUser(self::ADMIN))->post('/logout')->assertCookieExpired('h2o_signed_in');
    }

    public function testTheStatusQueryNeedsNoSession()
    {
        $response = $this->get('/estado')->assertStatus(204);

        $this->assertEmpty($response->headers->getCookies());
    }

    public function missingRecords(): array
    {
        return [
            ['/registro_resultado_muestra/999999'], ['/contactoForm/999999'], ['/vistaTomaMuestras/999999'],
            ['/tomaMuestras/999999'], ['/resultado/999999'], ['/resultadoVerMas/999999'], ['/users/999999'],
            ['/usuario_cliente/999999'], ['/encargado_muestra/999999'], ['/parametro/999999'],
        ];
    }

    /** @dataProvider missingRecords */
    public function testIdentifiersThatDoNotExistAreNotFound(string $uri)
    {
        $this->actingAs($this->createUser(self::ADMIN))->get($uri)->assertStatus(404);
    }

    public function testTheExcelDownloadDeclaresItsType()
    {
        $this->actingAs($this->createUser(self::ADMIN))->get('/resultado-list-excel')
            ->assertOk()
            ->assertHeader('Content-Type', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet');
    }

    public function testADisabledAccountGetsUnauthorizedInTheBackground()
    {
        $user = $this->createUser(self::ADMIN, 1);

        $this->actingAs($user)->postJson('/sendbasicemail', [])
            ->assertStatus(401)
            ->assertJson(['error' => Notice::SESSION]);
        $this->actingAs($user)->get('/home')->assertRedirect('/login');
    }

    public function testSigningInWithAnOpenSessionAnswersWhereToGo()
    {
        $this->actingAs($this->createUser(self::ADMIN))->postJson('/login', [])
            ->assertOk()
            ->assertJson(['redirect' => url('/home')]);
    }

    public function testTheSuccessNoticeIsAlsoShownWithoutJavaScript()
    {
        $this->actingAs($this->createUser(self::ADMIN))->followingRedirects()
            ->post('/usuario_cliente', ['documento' => 900779, 'NombreCompleto' => 'PRUEBA Sin JS'])
            ->assertSee('<noscript><p class="alert success" v-pre>' . Notice::SAVED, false);
    }

    public function testRoutesWithoutUseAreClosed()
    {
        $admin = $this->createUser(self::ADMIN);

        $this->actingAs($admin)->get('/password/confirm')->assertStatus(404);
        $this->actingAs($admin)->get('/Vista_Municipios')->assertStatus(404);
    }
}
