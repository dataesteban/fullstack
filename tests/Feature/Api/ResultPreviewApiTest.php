<?php

namespace Tests\Feature\Api;

use Illuminate\Support\Facades\DB;
use Tests\DatabaseTestCase;

class ResultPreviewApiTest extends DatabaseTestCase
{
    private const URL = '/api/resultados/vista-previa';

    /** @dataProvider roles */
    public function testEveryRoleGetsTheIrcaAndTheStateOfEachValueWithoutSaving(int $role)
    {
        $before = DB::table('resultado')->count();

        $response = $this->postJson(self::URL, [
            'color' => '20', 'ecoli' => '0', 'ph' => '7,2', 'conductividad' => '1500', 'cloro' => '',
        ], $this->loginAs($this->createUser($role)));

        $response->assertOk()
            ->assertJsonPath('data.irca', 18.5)
            ->assertJsonPath('data.nivel_riesgo', 'medio')
            ->assertJsonPath('data.resultado', 'NO APTO')
            ->assertJsonPath('data.alertas', ['Conductividad (in situ) fuera del límite aceptable.'])
            ->assertJsonPath('data.parametros.color', ['estado' => 'no_cumple', 'mensaje' => null])
            ->assertJsonPath('data.parametros.ph', ['estado' => 'cumple', 'mensaje' => null]);
        $this->assertArrayNotHasKey('cloro', $response->json('data.parametros'));
        $this->assertSame($before, DB::table('resultado')->count());
    }

    public function roles(): array
    {
        return [[self::ADMIN], [self::SECONDARY_ADMIN], [self::ADMINISTRATIVE]];
    }

    public function testAnInvalidValueLeavesTheIrcaEmptyAndSaysWhatToFix()
    {
        $this->postJson(self::URL, ['color' => '-5', 'ecoli' => '0'], $this->loginAs($this->createUser(self::ADMIN)))
            ->assertOk()
            ->assertJsonPath('data.irca', null)
            ->assertJsonPath('data.nivel_riesgo', null)
            ->assertJsonPath('data.resultado', null)
            ->assertJsonPath('data.parametros.color', [
                'estado' => 'invalido', 'mensaje' => 'Escriba un número mayor o igual a 0',
            ]);
    }

    public function testWithoutValuesTheParametersAreAnEmptyObject()
    {
        $response = $this->postJson(self::URL, [], $this->loginAs($this->createUser(self::ADMIN)));

        $response->assertOk()->assertJsonPath('data.irca', null);
        $this->assertStringContainsString('"parametros":{}', $response->getContent());
    }

    public function testItRequiresAToken()
    {
        $this->postJson(self::URL, ['color' => '1'])->assertStatus(401);
    }

    public function testListsAreRejected()
    {
        $this->postJson(self::URL, ['color' => ['1']], $this->loginAs($this->createUser(self::ADMIN)))
            ->assertStatus(422)
            ->assertJsonValidationErrors(['color'], 'errores');
    }

    public function testAMissingOrMisconfiguredParameterAnswersConflict()
    {
        $headers = $this->loginAs($this->createUser(self::ADMIN));
        DB::table('parametros')->where('nom_bd', 'color')->delete();

        $this->postJson(self::URL, ['color' => '1'], $headers)
            ->assertStatus(409)
            ->assertJsonPath('codigo', 'CONFLICTO');

        DB::table('parametros')->where('nom_bd', 'ecoli')->update(['maximo' => 'x']);
        $this->postJson(self::URL, ['ecoli' => '0'], $headers)->assertStatus(409);
    }

    public function testBooleansAreInvalidAsWhenSaving()
    {
        $this->postJson(self::URL, ['color' => true, 'ecoli' => false], $this->loginAs($this->createUser(self::ADMIN)))
            ->assertOk()
            ->assertJsonPath('data.irca', null)
            ->assertJsonPath('data.parametros.color.estado', 'invalido')
            ->assertJsonPath('data.parametros.ecoli.estado', 'invalido');
    }

    public function testEveryUserHasTheirOwnQuota()
    {
        $first = $this->loginAs($this->createUser(self::ADMIN));
        $second = $this->loginAs($this->createUser(self::ADMINISTRATIVE));

        foreach ([self::URL => 'postJson', '/api/perfil' => 'getJson'] as $url => $method) {
            $send = function (array $headers) use ($url, $method) {
                return $method === 'getJson' ? $this->getJson($url, $headers) : $this->postJson($url, [], $headers);
            };
            $limit = (int) $send($first)->headers->get('X-RateLimit-Limit');
            $send($first)->assertHeader('X-RateLimit-Remaining', $limit - 2);
            $send($second)->assertHeader('X-RateLimit-Remaining', $limit - 1);
        }
    }

    public function testItHasItsOwnRateLimit()
    {
        $headers = $this->loginAs($this->createUser(self::ADMIN));

        $this->postJson(self::URL, [], $headers)
            ->assertHeader('X-RateLimit-Limit', 120)
            ->assertHeader('X-RateLimit-Remaining', 119);
        $this->getJson('/api/perfil', $headers)->assertHeader('X-RateLimit-Limit', 60);
    }

    public function testWithoutATokenItIsLimitedByIp()
    {
        for ($attempt = 1; $attempt <= 120; $attempt++) {
            $this->postJson(self::URL, [], ['Authorization' => 'Bearer falso'])->assertStatus(401);
        }

        $this->postJson(self::URL, [])->assertStatus(429);
    }
}
