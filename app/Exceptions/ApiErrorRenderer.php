<?php

namespace App\Exceptions;

use Illuminate\Database\Eloquent\ModelNotFoundException;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
use Illuminate\Validation\ValidationException;
use Symfony\Component\HttpKernel\Exception\HttpExceptionInterface;
use Throwable;

/** Único formato de error de la API: JSON en español, sin trazas ni SQL, con un idError rastreable en el log. */
class ApiErrorRenderer
{
    /** estado => [código, mensaje por defecto] */
    private const ERRORS = [
        401 => ['NO_AUTENTICADO', 'Inicie sesión para continuar.'],
        403 => ['SIN_PERMISO', 'No tiene permiso para esta acción.'],
        404 => ['NO_ENCONTRADO', 'No se encontró lo solicitado.'],
        405 => ['METODO_NO_PERMITIDO', 'Método no permitido.'],
        409 => ['CONFLICTO', 'La operación entra en conflicto con los datos actuales.'],
        413 => ['VALIDACION', 'La solicitud es demasiado grande.'],
        422 => ['VALIDACION', 'Revise los datos enviados.'],
        429 => ['DEMASIADOS_INTENTOS', 'Demasiados intentos. Espere un momento e intente de nuevo.'],
        500 => ['ERROR_INTERNO', 'Ocurrió un error interno. Intente de nuevo.'],
        503 => ['NO_DISPONIBLE', 'El servicio no está disponible en este momento.'],
    ];

    private $logger;

    public function __construct(ErrorLogger $logger)
    {
        $this->logger = $logger;
    }

    public function render(Request $request, Throwable $exception): JsonResponse
    {
        $status = $this->resolveStatus($exception);
        [$code, $defaultMessage] = self::ERRORS[$status] ?? self::ERRORS[500];
        $route = $request->method() . ' ' . $request->getPathInfo();
        $errorId = bin2hex(random_bytes(3));

        $body = [
            'estado' => $status,
            'codigo' => $code,
            'mensaje' => $exception instanceof BusinessException ? $exception->getMessage() : $defaultMessage,
            'ruta' => $route,
        ];
        if ($exception instanceof ValidationException) {
            $body['ubicacion'] = $exception instanceof LocatedValidationException ? $exception->getLocation() : 'body';
            // Un solo mensaje por campo: el primero
            $body['errores'] = array_map(function (array $messages) {
                return $messages[0];
            }, $exception->errors());
        }
        if ($exception instanceof MalformedBodyException) {
            $body['ubicacion'] = 'body';
        }
        $body['idError'] = $errorId;

        $this->logger->log($exception, "idError $errorId $route -> $status", $status >= 500);
        $headers = $exception instanceof HttpExceptionInterface ? $exception->getHeaders() : [];

        return response()->json($body, $status, $headers);
    }

    private function resolveStatus(Throwable $exception): int
    {
        if ($exception instanceof ValidationException) {
            return 422;
        }
        if ($exception instanceof ModelNotFoundException) {
            return 404;
        }

        return $exception instanceof HttpExceptionInterface ? $exception->getStatusCode() : 500;
    }
}
