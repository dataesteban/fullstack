<?php

namespace Tests\Feature\Api;

use Tests\DatabaseTestCase;

class PermissionsApiTest extends DatabaseTestCase
{
    /** @dataProvider adminRoutes */
    public function testAdministrativeIsForbiddenFromManagement(string $method, string $uri)
    {
        $headers = $this->loginAs($this->createUser(self::ADMINISTRATIVE));

        $this->json($method, $uri, [], $headers)->assertStatus(403);
    }

    public function adminRoutes(): array
    {
        $routes = [['POST', '/api/muestras'], ['DELETE', '/api/muestras/1'], ['PATCH', '/api/usuarios/1/estado']];
        foreach (['clientes', 'encargados', 'parametros', 'usuarios'] as $module) {
            $routes[] = ['GET', "/api/$module"];
            $routes[] = ['POST', "/api/$module"];
            $routes[] = ['GET', "/api/$module/1"];
            $routes[] = ['PUT', "/api/$module/1"];
            $routes[] = ['DELETE', "/api/$module/1"];
        }

        return $routes;
    }

    /** @dataProvider openRoutes */
    public function testEveryRoleReachesTheSharedModules(string $uri)
    {
        foreach ([self::ADMIN, self::SECONDARY_ADMIN, self::ADMINISTRATIVE] as $role) {
            $this->getJson($uri, $this->loginAs($this->createUser($role)))->assertOk();
        }
    }

    public function openRoutes(): array
    {
        return [
            ['/api/perfil'], ['/api/muestras'], ['/api/resultados'], ['/api/resultados/parametros'],
            ['/api/departamentos'], ['/api/departamentos/1/municipios'],
        ];
    }

    /** @dataProvider protectedRoutes */
    public function testWithoutTokenEverythingIsUnauthorized(string $method, string $uri)
    {
        $this->json($method, $uri)->assertStatus(401);
    }

    public function protectedRoutes(): array
    {
        return [
            ['GET', '/api/muestras'], ['GET', '/api/resultados'], ['GET', '/api/resultados/excel'],
            ['GET', '/api/usuarios'], ['GET', '/api/departamentos'], ['DELETE', '/api/sesion'],
        ];
    }

    public function testAdministratorsReachManagement()
    {
        foreach ([self::ADMIN, self::SECONDARY_ADMIN] as $role) {
            $headers = $this->loginAs($this->createUser($role));
            foreach (['clientes', 'encargados', 'parametros', 'usuarios'] as $module) {
                $this->getJson("/api/$module", $headers)->assertOk();
            }
        }
    }
}
