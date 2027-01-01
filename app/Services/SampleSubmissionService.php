<?php

namespace App\Services;

use App\Exceptions\BusinessException;
use App\muestrasModel;
use App\SampleSubmissionKey;
use Illuminate\Database\QueryException;
use Illuminate\Support\Facades\DB;

/** Alta de muestras con clave de envío: reintentar la misma solicitud no crea otra muestra. */
class SampleSubmissionService
{
    private const DEADLOCK_ATTEMPTS = 3;

    private $samples;

    public function __construct(SampleService $samples)
    {
        $this->samples = $samples;
    }

    /**
     * La clave se inserta antes que la muestra: una petición simultánea espera en el índice único
     * y, cuando la primera confirma, falla y recibe la muestra ya creada.
     *
     * @param array $data Datos validados por SampleRequest.
     */
    public function create(int $userId, string $key, array $data): muestrasModel
    {
        $identity = ['user_id' => $userId, 'submission_key' => strtolower($key)];
        $hash = $this->hashPayload($data);

        try {
            return DB::transaction(function () use ($identity, $hash, $data) {
                $submission = SampleSubmissionKey::create($identity + ['payload_hash' => $hash]);
                $sample = $this->samples->save(new muestrasModel(), $data);
                $submission->sample_id = $sample->id_muestra;
                $submission->save();

                return $sample;
            }, self::DEADLOCK_ATTEMPTS);
        } catch (QueryException $exception) {
            $previous = SampleSubmissionKey::where($identity)->first();
            // El error fue de otra cosa, no de una clave repetida
            if ($previous === null) {
                throw $exception;
            }

            return $this->findCreatedSample($previous, $hash);
        }
    }

    private function findCreatedSample(SampleSubmissionKey $submission, string $hash): muestrasModel
    {
        if (! hash_equals($submission->payload_hash, $hash)) {
            throw new BusinessException(409, 'Esta clave de envío ya se usó con otros datos.');
        }
        $sample = muestrasModel::find($submission->sample_id);
        if ($sample === null) {
            throw new BusinessException(
                409,
                'La muestra de este envío ya se eliminó. Regístrela de nuevo como una muestra nueva.'
            );
        }

        return $sample;
    }

    /** El orden de los campos y enviar un número como texto no cambian los datos. */
    private function hashPayload(array $data): string
    {
        ksort($data);

        return hash('sha256', json_encode(array_map('strval', $data)));
    }
}
