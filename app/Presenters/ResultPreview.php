<?php

namespace App\Presenters;

/** Vista previa del IRCA tal como la entrega la API (contrato en docs/api.md). */
final class ResultPreview
{
    private const STATES = [
        ParameterReading::MET => 'cumple',
        ParameterReading::FAILED => 'no_cumple',
        ParameterReading::INVALID => 'invalido',
    ];

    /** @param array $form Resultado de ResultFormBuilder::buildPreview(). */
    public static function present(array $form): array
    {
        $evaluation = $form['evaluation'];
        // Los campos vacíos no aparecen
        $parameters = $form['readings']->filter(function (ParameterReading $reading) {
            return isset(self::STATES[$reading->getState()]);
        })->map(function (ParameterReading $reading) {
            return [
                'estado' => self::STATES[$reading->getState()],
                'mensaje' => $reading->isInvalid() ? $reading->describeProblem() : null,
            ];
        });

        return [
            'irca' => $evaluation ? $evaluation->getIrca() : null,
            'nivel_riesgo' => $evaluation ? $evaluation->getRiskLevel() : null,
            'resultado' => $evaluation ? $evaluation->getVerdict() : null,
            'alertas' => $evaluation ? $evaluation->getAlerts() : [],
            // Sin valores debe salir como objeto vacío, no como lista
            'parametros' => (object) $parameters->all(),
        ];
    }
}
