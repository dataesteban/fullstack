<?php

namespace Tests\Feature\Api;

use Tests\DatabaseTestCase;

class CatalogApiTest extends DatabaseTestCase
{
    /** @dataProvider modules */
    public function testFullCrudWithSearch(string $module, string $key, array $data, string $field, string $newValue)
    {
        $headers = $this->loginAs($this->createUser(self::SECONDARY_ADMIN));

        $created = $this->postJson("/api/$module", $data, $headers)->assertStatus(201);
        $id = $created->json("data.$key");
        $this->putJson("/api/$module/$id", [$field => $newValue] + $data, $headers)
            ->assertOk()
            ->assertJsonPath("data.$field", $newValue);
        $this->getJson("/api/$module?buscar=$newValue", $headers)->assertJsonPath("data.0.$key", $id);
        $this->getJson("/api/$module?buscar=no-existe-%", $headers)->assertJsonCount(0, 'data');
        $this->deleteJson("/api/$module/$id", [], $headers)->assertStatus(204);
        $this->getJson("/api/$module/$id", $headers)->assertStatus(404);
    }

    public function modules(): array
    {
        return [
            'clientes' => ['clientes', 'idCliente', [
                'documento' => 900002, 'NombreCompleto' => 'PRUEBA Cliente', 'Genero' => 'F',
                'Correo' => 'prueba@h2olab.test', 'Telefono' => '3000000000',
            ], 'NombreCompleto', 'PRUEBA Editado'],
            'encargados' => ['encargados', 'id_encargado', [
                'Nombre_completo' => 'PRUEBA Encargado', 'Cargo' => 'aprendiz', 'Genero' => 'M',
                'Correo' => 'prueba@h2olab.test', 'Telefono' => '3000000000',
            ], 'Nombre_completo', 'PRUEBA Editado'],
            'parametros' => ['parametros', 'id_parametro', [
                'Nom_parametro' => 'PRUEBA Parametro', 'Unidad_medida' => 'mg/L', 'metodo' => 'Fotometrico',
                'minimo' => '0', 'maximo' => '10',
            ], 'Nom_parametro', 'PRUEBA Editado'],
        ];
    }

    public function testDuplicatedClientDocumentIsRejected()
    {
        $this->createSample();
        $headers = $this->loginAs($this->createUser(self::ADMIN));

        $this->postJson('/api/clientes', ['documento' => 900001, 'NombreCompleto' => 'PRUEBA'], $headers)
            ->assertStatus(422)
            ->assertJsonValidationErrors(['documento'], 'errores');
        $this->getJson('/api/clientes/documento/900001', $headers)->assertJsonPath('data.NombreCompleto', 'PRUEBA Cliente');
    }
}
