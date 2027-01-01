<?php

namespace App\Services;

use App\muestrasModel;
use App\Presenters\RiskBadge;
use App\resultadoModel;
use Illuminate\Support\Collection;

/** Muestras con su estado de análisis, para el tablero y la lista. Manda el resultado más reciente. */
class SampleOverview
{
    public const PENDING = 'pendientes';
    public const WITH_RESULT = 'resultado';
    public const UNSUITABLE = 'no-aptas';

    private const NOT_SUITABLE = 'NO APTO';

    /**
     * Todas las muestras, de la más nueva a la más antigua.
     *
     * Son dos consultas en total, sin importar cuántas muestras haya.
     */
    public function findAll(?string $search = null): Collection
    {
        // La segunda fila de cada muestra reemplaza a la primera: queda la de id mayor
        $latestResults = resultadoModel::orderBy('id_resultado')
            ->get(['id_resultado', 'id_muestra', 'fecha_resultado', 'irca', 'nivel_riesgo', 'resultado'])
            ->keyBy('id_muestra');

        return $this->querySamples($search)->get()->toBase()->map(function ($sample) use ($latestResults) {
            return $this->describe($sample, $latestResults->get($sample->id_muestra));
        });
    }

    public function filterByState(Collection $samples, string $state): Collection
    {
        $filters = [
            self::PENDING => function (array $sample) {
                return ! $sample['tiene_resultado'];
            },
            self::WITH_RESULT => function (array $sample) {
                return $sample['tiene_resultado'];
            },
            self::UNSUITABLE => function (array $sample) {
                return $sample['no_apta'];
            },
        ];

        return isset($filters[$state]) ? $samples->filter($filters[$state])->values() : $samples;
    }

    private function querySamples(?string $search)
    {
        $query = muestrasModel::leftJoin('departamentos', 'muestra.id_departamento', '=', 'departamentos.id_departamento')
            ->leftJoin('municipios', 'muestra.id_municipio', '=', 'municipios.id_municipio')
            ->leftJoin('usuario_cliente', 'muestra.documento', '=', 'usuario_cliente.documento')
            ->select('muestra.*', 'departamentos.DepNombre', 'municipios.CiuNombre', 'usuario_cliente.NombreCompleto')
            ->orderBy('muestra.id_muestra', 'desc');
        if ($search === null) {
            return $query;
        }
        $pattern = '%' . addcslashes($search, '%_\\') . '%';

        return $query->where(function ($group) use ($pattern) {
            $group->where('muestra.documento', 'like', $pattern)->orWhere('muestra.id_muestra', 'like', $pattern);
        });
    }

    private function describe(muestrasModel $sample, ?resultadoModel $result): array
    {
        $isCalculated = $result !== null && $result->irca !== null;

        return $sample->toArray() + [
            'tiene_resultado' => $result !== null,
            // Los resultados históricos no tienen IRCA: no se sabe si el agua es apta
            'no_apta' => $isCalculated && $result->resultado === self::NOT_SUITABLE,
            'irca' => $isCalculated ? (float) $result->irca : null,
            'fecha_resultado' => $result->fecha_resultado ?? null,
            'nivel' => RiskBadge::describe($result),
        ];
    }
}
