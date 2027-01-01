<?php

namespace App\Irca;

/** Rango aceptable (inclusivo) de un parámetro y su puntaje de riesgo, si lo tiene. */
final class ParameterLimit
{
    private $key;
    private $name;
    private $minimum;
    private $maximum;
    private $score;

    public function __construct(string $key, string $name, ?float $minimum, ?float $maximum, ?float $score = null)
    {
        $this->key = $key;
        $this->name = $name;
        $this->minimum = $minimum;
        $this->maximum = $maximum;
        $this->score = $score;
    }

    public function getKey(): string
    {
        return $this->key;
    }

    public function getName(): string
    {
        return $this->name;
    }

    public function getScore(): ?float
    {
        return $this->score;
    }

    public function isMetBy(float $value): bool
    {
        return ($this->minimum === null || $value >= $this->minimum)
            && ($this->maximum === null || $value <= $this->maximum);
    }
}
