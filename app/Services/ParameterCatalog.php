<?php

namespace App\Services;

use App\Exceptions\BusinessException;
use App\Irca\Measurements;
use App\Irca\ParameterLimit;
use App\parametroModel;
use Illuminate\Support\Collection;

/** Lee de la tabla parametros los límites con los que se calcula el IRCA. */
class ParameterCatalog
{
    /**
     * Un parámetro por cada valor que se mide, en el orden en que se piden.
     *
     * @return \Illuminate\Support\Collection<int, parametroModel>
     */
    public function findMeasuredParameters(): Collection
    {
        return parametroModel::whereIn('nom_bd', Measurements::KEYS)
            ->orderBy('id_parametro')
            ->get()
            // Si hay parámetros repetidos manda el más antiguo, que es el de la norma
            ->unique('nom_bd')
            ->values()
            ->toBase();
    }

    /** @return ParameterLimit[] */
    public function getLimits(): array
    {
        return $this->findMeasuredParameters()
            ->map(function (parametroModel $parameter) {
                return $this->toLimit($parameter);
            })
            ->all();
    }

    /** Falla cerrado: con un límite o puntaje inválido no se calcula IRCA ni veredicto. */
    private function toLimit(parametroModel $parameter): ParameterLimit
    {
        $minimum = $this->readLimit($parameter->minimo);
        $maximum = $this->readLimit($parameter->maximo);
        $score = Measurements::toNumber($parameter->puntaje_irca);
        $isInvalidScore = $score !== null && ($score < 0 || $score > 100);
        if ($minimum === null || $maximum === null || $minimum > $maximum || $isInvalidScore) {
            throw new BusinessException(
                409,
                "El parámetro {$parameter->Nom_parametro} tiene un límite o puntaje inválido. "
                    . 'Pida a un administrador que lo corrija antes de guardar el resultado.'
            );
        }

        return new ParameterLimit($parameter->nom_bd, $parameter->Nom_parametro, $minimum, $maximum, $score);
    }

    private function readLimit($text): ?float
    {
        return preg_match(Measurements::VALUE_PATTERN, trim((string) $text))
            ? Measurements::toNumber($text)
            : null;
    }
}
