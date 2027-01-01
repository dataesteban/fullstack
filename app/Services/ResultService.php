<?php

namespace App\Services;

use App\Exceptions\BusinessException;
use App\Irca\IrcaCalculator;
use App\Irca\IrcaResult;
use App\Irca\Measurements;
use App\Irca\ParameterLimit;
use App\muestrasModel;
use App\resultadoModel;
use App\usuario_clienteModel;
use Illuminate\Validation\ValidationException;

/**
 * Único punto de escritura de resultados para la web y la API.
 *
 * El cliente, el encargado, el IRCA y el veredicto los pone el servidor.
 */
class ResultService
{
    private $calculator;
    private $catalog;

    public function __construct(IrcaCalculator $calculator, ParameterCatalog $catalog)
    {
        $this->calculator = $calculator;
        $this->catalog = $catalog;
    }

    /** @param array $data Datos validados por ResultRequest. */
    public function create(array $data, int $userId): resultadoModel
    {
        $result = new resultadoModel();
        $result->id_muestra = $data['id_muestra'];
        foreach (Measurements::KEYS as $key) {
            // ph admite null; las columnas antiguas no
            $result->{$key} = $key === 'ph' ? null : '';
        }
        $clientId = $this->findClientId((int) $result->id_muestra);
        if ($clientId === null) {
            throw ValidationException::withMessages(['id_muestra' => $this->describeMissingClient($result)]);
        }

        return $this->save($result, $data, $userId, $clientId);
    }

    /** Las claves ausentes en la entrada conservan su valor; las enviadas vacías se borran. */
    public function update(resultadoModel $result, array $data, int $userId): resultadoModel
    {
        $clientId = $this->findClientId((int) $result->id_muestra);
        if ($clientId === null) {
            throw new BusinessException(409, $this->describeMissingClient($result));
        }

        return $this->save($result, $data, $userId, $clientId);
    }

    public function delete(resultadoModel $result): void
    {
        $result->delete();
    }

    public function evaluate(resultadoModel $result): IrcaResult
    {
        $values = $result->getAttributes();
        $limits = $this->catalog->getLimits();
        $this->ensureEveryValueHasLimit($values, $limits);

        return $this->calculator->calculate($values, $limits);
    }

    /**
     * Calcula sin guardar, para mostrar el IRCA mientras se digita. Lo que no es un número se ignora.
     *
     * @param array $values Texto digitado, indexado por clave de parámetro.
     */
    public function preview(array $values): IrcaResult
    {
        $numbers = array_filter($values, function ($value) {
            return preg_match(Measurements::VALUE_PATTERN, (string) $value) === 1;
        });

        return $this->calculator->calculate($numbers, $this->catalog->getLimits());
    }

    /** Falla si llega un valor de un parámetro que ya no está configurado. */
    public function ensureConfigured(array $values): void
    {
        $this->ensureEveryValueHasLimit($values, $this->catalog->getLimits());
    }

    /** Alertas para consultar un resultado: un parámetro mal configurado se informa sin impedir verlo. */
    public function findAlerts(resultadoModel $result): array
    {
        try {
            return $this->evaluate($result)->getAlerts();
        } catch (BusinessException $exception) {
            return [$exception->getMessage()];
        }
    }

    /**
     * Falla cerrado si hay un valor cuyo parámetro no existe: sin esa fila dejaría de puntuar
     * (el escritorio puede borrarla directamente en la base).
     *
     * @param ParameterLimit[] $limits
     */
    private function ensureEveryValueHasLimit(array $values, array $limits): void
    {
        $configured = array_map(function (ParameterLimit $limit) {
            return $limit->getKey();
        }, $limits);

        foreach (array_diff(Measurements::KEYS, $configured) as $key) {
            if (trim((string) ($values[$key] ?? '')) !== '') {
                throw new BusinessException(
                    409,
                    "Falta el parámetro «{$key}» en la configuración. "
                        . 'Pida a un administrador que lo restablezca antes de guardar el resultado.'
                );
            }
        }
    }

    private function save(resultadoModel $result, array $data, int $userId, int $clientId): resultadoModel
    {
        foreach (array_intersect_key($data, array_flip(Measurements::KEYS)) as $key => $value) {
            $emptyValue = $key === 'ph' ? null : '';
            $result->{$key} = $value === null ? $emptyValue : str_replace(',', '.', $value);
        }

        $evaluation = $this->evaluate($result);
        if ($evaluation->getIrca() === null) {
            throw new BusinessException(422, 'Registre al menos un parámetro que puntúe en el IRCA.');
        }

        $result->fecha_resultado = $data['fecha_resultado'];
        $result->idCliente = $clientId;
        $result->id_encargado = $userId;
        $result->irca = $evaluation->getIrca();
        $result->nivel_riesgo = $evaluation->getRiskLevel();
        $result->resultado = $evaluation->getVerdict();
        $result->save();

        return $result;
    }

    private function findClientId(int $sampleId): ?int
    {
        $sample = muestrasModel::find($sampleId);
        $client = $sample === null ? null : usuario_clienteModel::where('documento', $sample->documento)->first();

        return $client === null ? null : (int) $client->idCliente;
    }

    private function describeMissingClient(resultadoModel $result): string
    {
        return muestrasModel::find($result->id_muestra) === null
            ? 'La muestra no existe.'
            : 'La muestra no tiene un cliente registrado. Edite la muestra e indique su nombre.';
    }
}
