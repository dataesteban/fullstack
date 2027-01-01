<?php

namespace App\Services;

use App\Exceptions\BusinessException;
use App\parametroModel;
use App\Presenters\ParameterReading;

/** Filas y cálculo del formulario de resultado, al abrirlo y en la vista previa. */
class ResultFormBuilder
{
    private $catalog;
    private $results;

    public function __construct(ParameterCatalog $catalog, ResultService $results)
    {
        $this->catalog = $catalog;
        $this->results = $results;
    }

    /** Vista previa: con un valor mal escrito no hay IRCA ni veredicto, serían de otro análisis. */
    public function buildPreview(callable $findValue): array
    {
        $form = $this->build($findValue);
        if ($form['readings']->contains->isInvalid()) {
            $form['evaluation'] = null;
        }

        return $form;
    }

    /**
     * Vista previa a partir de los valores por clave de parámetro, como los envía la API.
     *
     * @throws BusinessException 409 si un parámetro está mal configurado o falta, igual que al guardar.
     */
    public function buildPreviewByKey(array $values): array
    {
        $this->results->ensureConfigured($values);
        $form = $this->buildPreview(function (parametroModel $parameter) use ($values) {
            return $values[$parameter->nom_bd] ?? null;
        });
        if ($form['problem'] !== null) {
            throw new BusinessException(409, $form['problem']);
        }

        return $form;
    }

    /**
     * @param callable $findValue Recibe el parámetro y devuelve el texto escrito en su campo.
     * @return array{readings: \Illuminate\Support\Collection, evaluation: ?\App\Irca\IrcaResult, problem: ?string}
     */
    public function build(callable $findValue): array
    {
        $readings = $this->catalog->findMeasuredParameters()->mapWithKeys(
            function (parametroModel $parameter) use ($findValue) {
                return [$parameter->nom_bd => new ParameterReading($parameter, $findValue($parameter))];
            }
        );
        $values = $readings->map(function (ParameterReading $reading) {
            return $reading->getText();
        })->all();

        try {
            return ['readings' => $readings, 'evaluation' => $this->results->preview($values), 'problem' => null];
        } catch (BusinessException $exception) {
            return ['readings' => $readings, 'evaluation' => null, 'problem' => $exception->getMessage()];
        }
    }
}
