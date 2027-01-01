<?php

namespace App\Exceptions;

use Illuminate\Database\QueryException;
use Illuminate\Support\Facades\Log;
use Illuminate\Validation\ValidationException;
use PDOException;
use Throwable;

/**
 * Escribe el detalle técnico de un error sin datos sensibles.
 *
 * No registra cabeceras, cuerpo, valores de las consultas ni argumentos de la traza,
 * que es por donde se filtrarían contraseñas y tokens.
 */
class ErrorLogger
{
    public function log(Throwable $exception, string $context, bool $isServerError): void
    {
        $message = $context . ' ' . get_class($exception) . ': ' . $this->describe($exception);

        if (! $isServerError) {
            Log::info($message);

            return;
        }

        Log::error($message . "\n" . $this->formatTrace($exception));
    }

    private function describe(Throwable $exception): string
    {
        // Los mensajes de la base repiten los valores enviados: solo se anotan sus códigos
        if ($exception instanceof QueryException) {
            return $this->describeDatabaseError($exception) . ' | SQL: ' . $exception->getSql();
        }
        if ($exception instanceof PDOException) {
            return $this->describeDatabaseError($exception);
        }
        if ($exception instanceof ValidationException) {
            return 'campos: ' . implode(', ', array_keys($exception->errors()));
        }

        return $exception->getMessage();
    }

    private function describeDatabaseError(PDOException $exception): string
    {
        $info = $exception->errorInfo ?? [];

        return 'SQLSTATE ' . ($info[0] ?? $exception->getCode()) . ' código ' . ($info[1] ?? '?');
    }

    private function formatTrace(Throwable $exception): string
    {
        $lines = [$exception->getFile() . ':' . $exception->getLine()];
        foreach ($exception->getTrace() as $frame) {
            $lines[] = ($frame['file'] ?? '?') . ':' . ($frame['line'] ?? '?') . ' ' . $frame['function'];
        }

        return implode("\n", $lines);
    }
}
