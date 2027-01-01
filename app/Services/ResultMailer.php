<?php

namespace App\Services;

use App\Exceptions\BusinessException;
use App\Exceptions\ErrorLogger;
use App\Exceptions\SupportCode;
use Exception;
use Illuminate\Contracts\Mail\Mailer;
use Illuminate\Mail\Mailable;

class ResultMailer
{
    private const FAILURE_MESSAGE = 'No se pudo enviar el correo. Revise la conexión y la dirección, '
        . 'e intente de nuevo. Si sigue fallando, avise al administrador.';

    private $mailer;
    private $logger;

    public function __construct(Mailer $mailer, ErrorLogger $logger)
    {
        $this->mailer = $mailer;
        $this->logger = $logger;
    }

    /** @throws BusinessException Con 502 si el servidor de correo falla; el detalle queda solo en el log. */
    public function send(string $email, string $name, Mailable $message): void
    {
        try {
            $this->mailer->to([['email' => $email, 'name' => $name]])->send($message);
        } catch (Exception $exception) {
            // El transporte lanza excepciones de varios tipos: todas son "no se pudo enviar"
            $this->logger->log($exception, 'idError ' . SupportCode::getCurrent() . ' envío de correo', true);
            throw new BusinessException(502, self::FAILURE_MESSAGE, $exception);
        }
    }
}
