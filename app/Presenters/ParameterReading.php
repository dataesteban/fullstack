<?php

namespace App\Presenters;

use App\Irca\Measurements;
use App\Irca\ParameterLimit;
use App\parametroModel;

/** Un parámetro con el valor medido: límite legible, estado y posición en su escala. */
final class ParameterReading
{
    public const EMPTY_VALUE = 'empty';
    public const INVALID = 'invalid';
    public const MET = 'met';
    public const FAILED = 'failed';
    /** El parámetro tiene un límite mal configurado y no se puede juzgar el valor. */
    public const UNRATED = 'unrated';

    /** Tope del dibujo de cada escala; no es un límite de la norma. */
    private const SCALES = [
        'turbiedad' => 8, 'color' => 40, 'ph' => 14, 'cloro' => 3,
        'coliformes' => 20, 'ecoli' => 20, 'conductividad' => 1500,
    ];

    private $parameter;
    private $text;
    private $minimum;
    private $maximum;

    public function __construct(parametroModel $parameter, $text = null)
    {
        $this->parameter = $parameter;
        // Un true o false de la API se muestra tal cual, para que salga inválido y no como 1 o vacío
        $this->text = is_bool($text) ? var_export($text, true) : trim((string) $text);
        $this->minimum = Measurements::toNumber($parameter->minimo);
        $this->maximum = Measurements::toNumber($parameter->maximo);
    }

    public function getId(): int
    {
        return (int) $this->parameter->id_parametro;
    }

    public function getName(): string
    {
        return (string) $this->parameter->Nom_parametro;
    }

    /** Valor tal como está escrito. */
    public function getText(): string
    {
        return $this->text;
    }

    public function getScore(): ?float
    {
        return Measurements::toNumber($this->parameter->puntaje_irca);
    }

    public function getUnit(): string
    {
        $unit = (string) $this->parameter->Unidad_medida;

        // El pH no tiene unidad; la base guarda "PH"
        return strcasecmp($unit, 'ph') === 0 ? '' : $unit;
    }

    public function describeLimit(): string
    {
        if ($this->minimum === null || $this->maximum === null) {
            return 'Sin límite válido';
        }
        $unit = $this->getUnit() === '' ? '' : ' ' . $this->getUnit();
        if ($this->maximum === 0.0) {
            return '0' . $unit;
        }
        if ($this->minimum === 0.0) {
            return 'hasta ' . Format::number($this->maximum) . $unit;
        }

        return Format::number($this->minimum) . ' a ' . Format::number($this->maximum) . $unit;
    }

    public function getState(): string
    {
        if ($this->text === '') {
            return self::EMPTY_VALUE;
        }
        if (preg_match(Measurements::VALUE_PATTERN, $this->text) !== 1) {
            return self::INVALID;
        }
        if ($this->minimum === null || $this->maximum === null) {
            return self::UNRATED;
        }
        $limit = new ParameterLimit(
            (string) $this->parameter->nom_bd,
            $this->getName(),
            $this->minimum,
            $this->maximum
        );

        return $limit->isMetBy(Measurements::toNumber($this->text)) ? self::MET : self::FAILED;
    }

    public function isInvalid(): bool
    {
        return $this->getState() === self::INVALID;
    }

    /** Qué corregir en un valor inválido. */
    public function describeProblem(): string
    {
        return strpos($this->text, '-') === 0 ? 'Escriba un número mayor o igual a 0' : 'Escriba un número';
    }

    /**
     * Posiciones en porcentaje de la franja aceptable y de la marca del valor.
     *
     * @return array{left: float, width: float, mark: float|null}|null Null si no hay límites que dibujar.
     */
    public function locateOnScale(): ?array
    {
        if ($this->minimum === null || $this->maximum === null) {
            return null;
        }
        $hasNumber = in_array($this->getState(), [self::MET, self::FAILED], true);
        $left = $this->toPercent($this->minimum);

        return [
            'left' => $left,
            'width' => max(0, $this->toPercent($this->maximum) - $left),
            'mark' => $hasNumber ? $this->toPercent(Measurements::toNumber($this->text)) : null,
        ];
    }

    private function toPercent(float $value): float
    {
        $scale = self::SCALES[$this->parameter->nom_bd] ?? max(1, $this->maximum * 2);

        return round(min(100, max(0, $value / $scale * 100)), 2);
    }
}
