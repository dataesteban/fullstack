<?php

namespace Tests\Feature;

use App\Presenters\Notice;
use Illuminate\Support\Facades\Log;
use Illuminate\Support\Facades\Route;
use Tests\DatabaseTestCase;

/** Avisos de la web: tipo y texto según el resultado, sin detalles técnicos. */
class NoticeTest extends DatabaseTestCase
{
    protected function setUp(): void
    {
        parent::setUp();
        config(['app.debug' => true]);
        Route::middleware('web')->any('/prueba-fallo', function () {
            throw new \RuntimeException('SQLSTATE secreto');
        });
    }

    public function testAFailureInTheBackgroundAnswersGenericTextAndACodeThatIsLogged()
    {
        Log::spy();

        $response = $this->postJson('/prueba-fallo')->assertStatus(500)->assertJson(['error' => Notice::SERVER]);

        $code = $response->json('idError');
        $this->assertStringNotContainsString('secreto', $response->getContent());
        Log::shouldHaveReceived('error')->withArgs(function (string $message) use ($code) {
            return strpos($message, "idError $code") === 0;
        });
    }

    public function testTheErrorPageShowsTheCodeAndNoTraceEvenInDebugMode()
    {
        $this->get('/prueba-fallo')
            ->assertStatus(500)
            ->assertSee(Notice::SERVER)
            ->assertSee('Código de soporte: ' . request()->attributes->get('idError'))
            ->assertDontSee('secreto');
    }

    public function testAForbiddenPageSaysWhy()
    {
        $this->actingAs($this->createUser(self::ADMINISTRATIVE))
            ->get('/users')
            ->assertStatus(403)
            ->assertSee('No tiene permiso para esta acción.');
    }

    public function testAnInvalidFormEndsWithTheValidationNotice()
    {
        $this->actingAs($this->createUser(self::ADMIN))->from('/tomaMuestraAgregar')->followingRedirects()
            ->post('/tomaMuestras', [])
            ->assertSee('data-flash="' . Notice::VALIDATION . '" data-kind="validation"', false);
    }

    public function testAFailedLoginAlsoEndsWithANotice()
    {
        $this->from('/login')->followingRedirects()
            ->post('/login', ['email' => 'nadie@h2olab.test', 'password' => 'x'])
            ->assertSee('data-kind="validation"', false);
    }

    public function testEverySaveUsesTheSameText()
    {
        $this->actingAs($this->createUser(self::ADMIN))
            ->post('/usuario_cliente', ['documento' => 900778, 'NombreCompleto' => 'PRUEBA Aviso'])
            ->assertSessionHas('status', Notice::SAVED);
    }
}
