<?php

namespace App\Services;

use Illuminate\Cache\RateLimiter;
use Illuminate\Contracts\Cache\Repository;
use Illuminate\Support\Facades\DB;
use RuntimeException;

/**
 * Cupo de ingresos fallidos por minuto, igual para la web y la API.
 *
 * Cada intento se cuenta antes de evaluar la clave y se devuelve si fue correcta, para que los que llegan a la vez
 * no pasen todos. La cuenta se identifica por el peso con el que la base compara el correo, exista o no: así las
 * variantes que abren la misma cuenta comparten cupo y la respuesta no revela cuáles existen.
 */
class LoginThrottle
{
    private const ACCOUNT_ATTEMPTS = 5;
    private const IP_ATTEMPTS = 20;
    private const DECAY_SECONDS = 60;

    private $limiter;
    private $cache;

    public function __construct(RateLimiter $limiter, Repository $cache)
    {
        $this->limiter = $limiter;
        $this->cache = $cache;
    }

    /** Cuenta un intento. Devuelve 0 si puede evaluarse, o los segundos que faltan para poder intentar. */
    public function reserveAttempt(string $email, string $ip): int
    {
        $limits = [
            $this->buildAccountKey($email) => self::ACCOUNT_ATTEMPTS,
            $this->buildIpKey($ip) => self::IP_ATTEMPTS,
        ];
        $seconds = 0;
        foreach ($limits as $key => $attempts) {
            if ($this->limiter->tooManyAttempts($key, $attempts)) {
                $seconds = max($seconds, 1, $this->limiter->availableIn($key));
            }
        }
        if ($seconds > 0) {
            return $seconds;
        }
        foreach ($limits as $key => $attempts) {
            // Otra petición pudo contar entre la consulta y este intento
            if ($this->limiter->hit($key, self::DECAY_SECONDS) > $attempts) {
                $seconds = max($seconds, 1, $this->limiter->availableIn($key));
            }
        }

        return $seconds;
    }

    /** La clave era correcta: la cuenta queda sin intentos y la IP recupera el que se contó. */
    public function releaseAttempt(string $email, string $ip): void
    {
        $this->limiter->clear($this->buildAccountKey($email));
        $ipKey = $this->buildIpKey($ip);
        if ($this->limiter->attempts($ipKey) > 0) {
            $this->cache->decrement($ipKey);
        }
    }

    private function buildIpKey(string $ip): string
    {
        return 'login-ip|' . $ip;
    }

    private function buildAccountKey(string $email): string
    {
        return 'login-account|' . sha1($this->findComparisonWeight($email));
    }

    /** Dos textos que la columna users.email considera iguales tienen el mismo peso. */
    private function findComparisonWeight(string $email): string
    {
        $column = DB::selectOne(
            'SELECT CHARACTER_SET_NAME AS charset, COLLATION_NAME AS collation FROM information_schema.COLUMNS '
                . "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'users' AND COLUMN_NAME = 'email'"
        );
        // Los nombres van dentro de la consulta: no admiten parámetros
        if ($column === null || preg_match('/^\w+$/', $column->charset . $column->collation) !== 1) {
            throw new RuntimeException('No se pudo leer el cotejamiento de users.email.');
        }
        $weigh = "WEIGHT_STRING(CONVERT(? USING {$column->charset}) COLLATE {$column->collation})";

        // La comparación ignora los espacios finales, también los que no son ASCII: se quita su peso
        return DB::selectOne("SELECT HEX(TRIM(TRAILING {$weigh} FROM {$weigh})) AS weight", [' ', $email])->weight;
    }
}
