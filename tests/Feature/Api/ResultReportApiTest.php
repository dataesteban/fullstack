<?php

namespace Tests\Feature\Api;

use Tests\DatabaseTestCase;

class ResultReportApiTest extends DatabaseTestCase
{
    /** @dataProvider roles */
    public function testEveryRoleDownloadsTheReport(int $role)
    {
        $headers = $this->loginAs($this->createUser($role));
        $id = $this->postJson('/api/resultados', [
            'id_muestra' => $this->createSample(), 'fecha_resultado' => '2026-12-31', 'color' => '10',
        ], $headers)->json('data.id_resultado');

        $response = $this->get("/api/resultados/$id/informe", $headers);

        $response->assertOk()->assertHeader('Content-Type', 'application/pdf');
        $this->assertRegExp(
            "/^attachment; filename=\"resultado-$id-\\d{8}-\\d{4}\\.pdf\"$/",
            $response->headers->get('Content-Disposition')
        );
        $this->assertStringStartsWith('%PDF', $response->getContent());
    }

    public function roles(): array
    {
        return [[self::ADMIN], [self::SECONDARY_ADMIN], [self::ADMINISTRATIVE]];
    }

    public function testErrorsUseTheApiFormat()
    {
        $this->getJson('/api/resultados/1/informe')->assertStatus(401)->assertJsonPath('codigo', 'NO_AUTENTICADO');
        $headers = $this->loginAs($this->createUser(self::ADMIN));
        $this->getJson('/api/resultados/999999/informe', $headers)
            ->assertStatus(404)->assertJsonPath('codigo', 'NO_ENCONTRADO');
        $this->getJson('/api/resultados/abc/informe', $headers)
            ->assertStatus(422)->assertJsonPath('ubicacion', 'path');
    }
}
