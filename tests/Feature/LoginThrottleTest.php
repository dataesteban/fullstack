<?php

namespace Tests\Feature;

use Illuminate\Support\Facades\Auth;
use Illuminate\Support\Facades\Cache;
use Illuminate\Support\Facades\DB;
use Illuminate\Support\Facades\Hash;
use Tests\DatabaseTestCase;

/** Cupo de ingresos fallidos, en la web y en la API. */
class LoginThrottleTest extends DatabaseTestCase
{
    /** @dataProvider entrances */
    public function testAccentsAndCapitalsDoNotResetTheQuotaOfAnAccount(string $url, int $failureStatus)
    {
        $email = $this->createUser(self::ADMIN)->email;
        for ($attempt = 1; $attempt <= 5; $attempt++) {
            $this->postJson($url, ['email' => $email, 'password' => 'mala'])->assertStatus($failureStatus);
        }

        foreach ([$email, strtoupper($email), str_replace('e', 'é', $email)] as $variant) {
            $this->postJson($url, ['email' => $variant, 'password' => self::PASSWORD])->assertStatus(429);
        }
    }

    /** @dataProvider entrances */
    public function testAnUnknownEmailIsLimitedTheSameWay(string $url, int $failureStatus)
    {
        for ($attempt = 1; $attempt <= 5; $attempt++) {
            $this->postJson($url, ['email' => 'nadie@h2olab.test', 'password' => 'mala'])->assertStatus($failureStatus);
        }

        $this->postJson($url, ['email' => ' Nádie@h2olab.test', 'password' => 'mala'])->assertStatus(429);
    }

    /** @dataProvider entrances */
    public function testEveryIpHasACapOfFailedAttempts(string $url, int $failureStatus)
    {
        for ($attempt = 1; $attempt <= 20; $attempt++) {
            $this->postJson($url, ['email' => "nadie$attempt@h2olab.test", 'password' => 'mala'])
                ->assertStatus($failureStatus);
        }

        $this->postJson($url, ['email' => 'otro@h2olab.test', 'password' => 'mala'])->assertStatus(429);
    }

    /** @dataProvider variants */
    public function testAVariantAnswersTheSameWhetherTheAccountExists(
        string $url,
        int $failureStatus,
        string $from,
        string $to,
        ?bool $isSameAccount
    ) {
        $existing = $this->createUser(self::ADMIN)->email;
        $unknown = str_replace('@', '.nadie@', $existing);
        $statuses = [];
        foreach ([$existing, $unknown] as $email) {
            Cache::flush();
            for ($attempt = 1; $attempt <= 5; $attempt++) {
                $this->postJson($url, ['email' => $email, 'password' => 'mala'])->assertStatus($failureStatus);
            }
            $variant = $from === '' ? $email . $to : preg_replace('/' . preg_quote($from, '/') . '/', $to, $email, 1);
            $statuses[] = $this->postJson($url, ['email' => $variant, 'password' => 'mala'])->getStatusCode();
        }

        $this->assertSame($statuses[0], $statuses[1]);
        // El guion blando no tiene respuesta fija: basta con que no distinga entre las dos cuentas
        if ($isSameAccount !== null) {
            $this->assertSame(429, $statuses[0]);
        }
    }

    public function variants(): array
    {
        // texto que se cambia ('' = se agrega al final), reemplazo y si la base lo considera el mismo correo
        $changes = [
            'punto de ancho completo' => ['.', "\u{FF0E}", true],
            'letra de ancho completo' => ['h', "\u{FF48}", true],
            'letra circulada' => ['h', "\u{24D7}", true],
            'espacio de ancho cero' => ['@', "\u{200B}@", true],
            'espacio duro al final' => ['', "\u{00A0}", true],
            'tilde descompuesta' => ['a', "a\u{0301}", true],
            'guion blando' => ['@', "\u{00AD}@", null],
        ];
        $cases = [];
        foreach ($this->entrances() as $entrance => [$url, $failureStatus]) {
            foreach ($changes as $name => [$from, $to, $isSameAccount]) {
                $cases["$entrance, $name"] = [$url, $failureStatus, $from, $to, $isSameAccount];
            }
        }

        return $cases;
    }

    /** @dataProvider entrances */
    public function testAnAttemptCountsBeforeThePasswordIsChecked(string $url, int $failureStatus)
    {
        $email = $this->createUser(self::ADMIN)->email;
        $attempt = ['email' => $email, 'password' => 'mala'];
        for ($number = 1; $number <= 4; $number++) {
            $this->postJson($url, $attempt)->assertStatus($failureStatus);
        }
        // Mientras se evalúa el quinto llega otro
        $meanwhile = null;
        // La búsqueda del usuario ocurre durante la evaluación, ya con el intento contado
        DB::listen(function ($query) use (&$meanwhile, $url, $attempt) {
            if ($meanwhile === null && strpos($query->sql, 'from `users` where `email`') !== false) {
                $meanwhile = 0;
                $meanwhile = $this->postJson($url, $attempt)->getStatusCode();
            }
        });

        $this->postJson($url, $attempt)->assertStatus($failureStatus);

        $this->assertSame(429, $meanwhile);
    }

    /** @dataProvider entrances */
    public function testWithoutAnAccountAHashIsStillComputed(string $url, int $failureStatus)
    {
        Hash::shouldReceive('make')->once()->andReturn('');

        $this->postJson($url, ['email' => 'nadie@h2olab.test', 'password' => 'mala'])->assertStatus($failureStatus);
    }

    /** @dataProvider entrances */
    public function testCorrectPasswordsDoNotUseUpTheCapOfTheIp(string $url, int $failureStatus)
    {
        $email = $this->createUser(self::ADMIN)->email;
        for ($number = 1; $number <= 25; $number++) {
            $status = $this->postJson($url, ['email' => $email, 'password' => self::PASSWORD])->getStatusCode();
            $this->assertNotSame(429, $status);
            Auth::guard('web')->logout();
        }

        $this->postJson($url, ['email' => $email, 'password' => 'mala'])->assertStatus($failureStatus);
    }

    /** Ruta de ingreso y código de una clave errada. */
    public function entrances(): array
    {
        return ['API' => ['/api/sesion', 401], 'web' => ['/login', 422]];
    }
}
