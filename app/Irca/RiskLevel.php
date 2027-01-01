<?php

namespace App\Irca;

/** Niveles de riesgo del IRCA (Resolución 2115 de 2007). */
final class RiskLevel
{
    public const NONE = 'sin riesgo';
    public const LOW = 'bajo';
    public const MEDIUM = 'medio';
    public const HIGH = 'alto';
    public const UNFEASIBLE = 'inviable sanitariamente';
    public const NOT_CALCULATED = 'sin calcular';

    /** Nivel => porcentaje máximo (inclusivo) del IRCA redondeado a un decimal. */
    private const UPPER_BOUNDS = [
        self::NONE => 5.0,
        self::LOW => 14.0,
        self::MEDIUM => 35.0,
        self::HIGH => 80.0,
    ];

    public static function classify(float $irca): string
    {
        $rounded = round($irca, 1);

        foreach (self::UPPER_BOUNDS as $level => $upperBound) {
            if ($rounded <= $upperBound) {
                return $level;
            }
        }

        return self::UNFEASIBLE;
    }
}
