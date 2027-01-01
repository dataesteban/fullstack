<?php

namespace App\Presenters;

use App\Irca\RiskLevel;

/** Cómo se muestra el estado de una muestra: siempre color, icono y texto. */
final class RiskBadge
{
    private const PENDING = ['key' => 'pending', 'label' => 'Pendiente', 'icon' => 'clock-outline'];
    private const NOT_CALCULATED = ['key' => 'pending', 'label' => 'Sin calcular', 'icon' => 'clipboard-check-outline'];

    private const LEVELS = [
        RiskLevel::NONE => ['key' => 'none', 'label' => 'Sin riesgo', 'icon' => 'check-circle-outline'],
        RiskLevel::LOW => ['key' => 'low', 'label' => 'Riesgo bajo', 'icon' => 'information-outline'],
        RiskLevel::MEDIUM => ['key' => 'medium', 'label' => 'Riesgo medio', 'icon' => 'alert-outline'],
        RiskLevel::HIGH => ['key' => 'high', 'label' => 'Riesgo alto', 'icon' => 'alert-octagon-outline'],
        RiskLevel::UNFEASIBLE => ['key' => 'unviable', 'label' => 'Inviable sanitariamente', 'icon' => 'cancel'],
    ];

    /**
     * @param object|null $result Resultado con irca y nivel_riesgo, o null si la muestra no tiene.
     * @return array{key: string, label: string, icon: string}
     */
    public static function describe($result): array
    {
        if ($result === null) {
            return self::PENDING;
        }

        return $result->irca === null ? self::NOT_CALCULATED : self::describeLevel($result->nivel_riesgo);
    }

    public static function describeLevel(?string $level): array
    {
        return self::LEVELS[$level] ?? self::PENDING;
    }
}
