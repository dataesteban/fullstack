<?php

namespace Tests;

use App\User;
use Illuminate\Support\Facades\Artisan;
use Illuminate\Support\Facades\DB;
use PDO;
use PDOException;

/**
 * Pruebas contra MySQL en la base aparte h2o-lab-test, creada desde schema.sql más las migraciones.
 *
 * Cada prueba corre en una transacción que se deshace; si no hay MySQL se omiten.
 */
abstract class DatabaseTestCase extends TestCase
{
    protected const ADMIN = 0;
    protected const SECONDARY_ADMIN = 1;
    protected const ADMINISTRATIVE = 2;
    protected const PASSWORD = 'PRUEBA-clave-123';

    private const DATABASE = 'h2o-lab-test';

    /** Cada parte de una corrida en paralelo usa su propia base: h2o-lab-test-<n>. */
    private const SHARD_VARIABLE = 'H2O_TEST_SHARD';

    private static $isDatabaseReady = false;

    protected function setUp(): void
    {
        parent::setUp();

        config(['database.default' => 'mysql', 'database.connections.mysql.database' => $this->getDatabaseName()]);
        DB::purge('mysql');
        $this->prepareDatabase();
        DB::beginTransaction();
    }

    protected function tearDown(): void
    {
        if (self::$isDatabaseReady) {
            DB::rollBack();
            DB::disconnect();
        }

        parent::tearDown();
    }

    protected function createUser(int $role, int $status = 0): User
    {
        static $sequence = 0;
        $sequence++;
        $user = new User();
        $user->forceFill([
            'name' => 'PRUEBA usuario ' . $sequence,
            'email' => "prueba{$sequence}@h2olab.test",
            'password' => bcrypt(self::PASSWORD),
            'Tipo_usuario' => $role,
            'estado' => $status,
        ])->save();

        return $user;
    }

    protected function loginAs(User $user): array
    {
        $token = app(\App\Services\TokenService::class)->issue($user->id)[0];

        return ['Authorization' => 'Bearer ' . $token];
    }

    protected function sampleData(array $overrides = []): array
    {
        return $overrides + [
            'documento' => 900001,
            'NombreCompleto' => 'PRUEBA Cliente',
            'fecha_rrecepcion' => '2026-12-30',
            'hora_rrecepcion' => '10:00',
            'fecha_muestreo' => '2026-12-30',
            'hora_muestreo' => '08:00',
            'punto_muestreo' => 'PRUEBA punto',
            'direccion' => 'PRUEBA dirección',
            'tipo_muestra' => 'Simple',
            'longitud' => '-74.08',
            'latitud' => '4.60',
            'altitud' => '2600',
            'id_departamento' => 1,
            'id_municipio' => 1,
        ];
    }

    protected function createSample(array $overrides = []): int
    {
        return app(\App\Services\SampleService::class)
            ->save(new \App\muestrasModel(), $this->sampleData($overrides))
            ->id_muestra;
    }

    private function getDatabaseName(): string
    {
        $shard = (int) getenv(self::SHARD_VARIABLE);

        return $shard > 0 ? self::DATABASE . '-' . $shard : self::DATABASE;
    }

    private function prepareDatabase(): void
    {
        if (self::$isDatabaseReady) {
            return;
        }
        $config = config('database.connections.mysql');
        try {
            $server = new PDO(
                "mysql:host={$config['host']};port={$config['port']}",
                $config['username'],
                $config['password'],
                [PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION]
            );
        } catch (PDOException $exception) {
            $this->markTestSkipped('MySQL no está disponible.');
        }
        $database = $this->getDatabaseName();
        $server->exec("DROP DATABASE IF EXISTS `$database`");
        $server->exec("CREATE DATABASE `$database` CHARACTER SET utf8mb4");

        $script = file_get_contents(database_path('schema.sql'));
        foreach (preg_split('/;\r?\n/', $script) as $statement) {
            $statement = trim(preg_replace('/^--.*$/m', '', $statement));
            if ($statement !== '') {
                DB::unprepared($statement);
            }
        }
        Artisan::call('migrate', ['--force' => true]);
        self::$isDatabaseReady = true;
    }
}
