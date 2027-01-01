<?php

namespace App\Irca;

/** Parámetros medidos en un resultado; cada clave es una columna de la tabla resultado. */
final class Measurements
{
    public const KEYS = ['conductividad', 'cloro', 'turbiedad', 'color', 'coliformes', 'ecoli', 'ph'];

    /** Número no negativo, con punto o coma decimal. */
    public const VALUE_PATTERN = '/^\d{1,9}([.,]\d{1,4})?$/';

    /** Devuelve el número escrito, o null si no hay un número (parámetro no analizado). */
    public static function toNumber($value): ?float
    {
        if (! is_scalar($value)) {
            return null;
        }
        $normalized = str_replace(',', '.', trim((string) $value));

        return is_numeric($normalized) ? (float) $normalized : null;
    }
}
