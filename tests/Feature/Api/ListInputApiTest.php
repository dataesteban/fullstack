<?php

namespace Tests\Feature\Api;

use Tests\DatabaseTestCase;

class ListInputApiTest extends DatabaseTestCase
{
    public function listInputs(): array
    {
        $fields = [
            'clientes' => ['documento', 'NombreCompleto', 'Telefono', 'Correo'],
            'encargados' => ['Nombre_completo', 'Cargo', 'Genero', 'Correo', 'Telefono'],
            'parametros' => ['Nom_parametro', 'nom_bd', 'minimo', 'maximo', 'puntaje_irca'],
            'usuarios' => ['name', 'email', 'password', 'Tipo_usuario'],
            'muestras' => ['documento', 'id_departamento', 'latitud'],
            'resultados' => ['id_muestra', 'cloro', 'fecha_resultado'],
            'sesion' => ['email', 'password'],
        ];
        $cases = [['GET', '/api/muestras?buscar[]=a', []], ['GET', '/api/usuarios?buscar[]=a', []]];
        foreach ($fields as $module => $names) {
            foreach ($names as $name) {
                $cases["$module.$name"] = ['POST', "/api/$module", [$name => ['a']]];
            }
        }

        return $cases;
    }

    /** @dataProvider listInputs */
    public function testListsAreRejectedAsInvalidData(string $method, string $uri, array $body)
    {
        $this->json($method, $uri, $body, $this->loginAs($this->createUser(self::ADMIN)))->assertStatus(422);
    }
}
