<?php

namespace App\Irca;

final class IrcaResult
{
    private const SUITABLE = 'APTO';
    private const NOT_SUITABLE = 'NO APTO';

    private $irca;
    private $alerts;
    private $analyzedScore;
    private $failedScore;

    public function __construct(?float $irca, array $alerts, float $analyzedScore = 0.0, float $failedScore = 0.0)
    {
        $this->irca = $irca;
        $this->alerts = $alerts;
        $this->analyzedScore = $analyzedScore;
        $this->failedScore = $failedScore;
    }

    /** Suma de puntajes de los parámetros analizados. */
    public function getAnalyzedScore(): float
    {
        return $this->analyzedScore;
    }

    /** Suma de puntajes de los parámetros analizados que incumplen. */
    public function getFailedScore(): float
    {
        return $this->failedScore;
    }

    /** Porcentaje con un decimal, o null si no se analizó ningún parámetro con puntaje. */
    public function getIrca(): ?float
    {
        return $this->irca;
    }

    public function getRiskLevel(): ?string
    {
        return $this->irca === null ? null : RiskLevel::classify($this->irca);
    }

    public function getVerdict(): ?string
    {
        if ($this->irca === null) {
            return null;
        }

        return $this->getRiskLevel() === RiskLevel::NONE ? self::SUITABLE : self::NOT_SUITABLE;
    }

    /** Parámetros sin puntaje que se salen del límite (no alteran el IRCA). */
    public function getAlerts(): array
    {
        return $this->alerts;
    }
}
