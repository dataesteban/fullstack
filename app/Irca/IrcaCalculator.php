<?php

namespace App\Irca;

/** IRCA por muestra: puntajes de lo que incumple / puntajes de lo analizado × 100. */
class IrcaCalculator
{
    /**
     * @param array            $values Valores medidos indexados por clave de parámetro.
     * @param ParameterLimit[] $limits
     */
    public function calculate(array $values, array $limits): IrcaResult
    {
        $analyzedScore = 0.0;
        $failedScore = 0.0;
        $alerts = [];

        foreach ($limits as $limit) {
            $value = Measurements::toNumber($values[$limit->getKey()] ?? null);
            if ($value === null) {
                continue;
            }
            $isMet = $limit->isMetBy($value);
            if ($limit->getScore() === null) {
                if (! $isMet) {
                    $alerts[] = $limit->getName() . ' fuera del límite aceptable.';
                }
                continue;
            }
            $analyzedScore += $limit->getScore();
            $failedScore += $isMet ? 0.0 : $limit->getScore();
        }

        $irca = $analyzedScore > 0 ? round($failedScore / $analyzedScore * 100, 1) : null;

        return new IrcaResult($irca, $alerts, $analyzedScore, $failedScore);
    }
}
