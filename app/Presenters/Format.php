<?php

namespace App\Presenters;

/** Formatos de la interfaz en español. */
final class Format
{
    /** Número con coma decimal y sin ceros de sobra. */
    public static function number(float $value): string
    {
        return str_replace('.', ',', (string) round($value, 4));
    }

    /** AAAA-MM-DD como DD/MM/AAAA; si no tiene ese formato se deja igual. */
    public static function date(?string $date): string
    {
        return preg_match('/^(\d{4})-(\d{2})-(\d{2})/', (string) $date, $parts)
            ? "{$parts[3]}/{$parts[2]}/{$parts[1]}"
            : (string) $date;
    }
}
