<?php

namespace App\Exceptions;

use App\Presenters\Notice;
use Illuminate\Foundation\Exceptions\Handler as ExceptionHandler;
use Illuminate\Support\Arr;
use Illuminate\Validation\ValidationException;
use Symfony\Component\HttpKernel\Exception\HttpException;
use Throwable;

class Handler extends ExceptionHandler
{
    /**
     * A list of the exception types that are not reported.
     *
     * @var array
     */
    protected $dontReport = [
        //
    ];

    /**
     * A list of the inputs that are never flashed for validation exceptions.
     *
     * @var array
     */
    protected $dontFlash = [
        '_token',
        'password',
        'password_confirmation',
    ];

    /**
     * Los errores de la API los registra ApiErrorRenderer con su idError; aquí se omiten.
     */
    public function report(Throwable $exception)
    {
        if (request()->is('api/*') || ! $this->shouldReport($exception)) {
            return;
        }

        $context = 'idError ' . SupportCode::getCurrent() . ' ' . request()->method() . ' ' . request()->getPathInfo();
        app(ErrorLogger::class)->log($exception, $context, true);
    }

    /**
     * En la web, un rechazo del negocio vuelve al formulario (o responde JSON a las peticiones de la página).
     */
    public function render($request, Throwable $exception)
    {
        if ($request->is('api/*')) {
            return app(ApiErrorRenderer::class)->render($request, $exception);
        }
        if ($exception instanceof BusinessException && ! $request->isMethod('get')) {
            return $this->renderWebRejection($request, $exception);
        }

        return parent::render($request, $exception);
    }

    /**
     * Igual que Laravel, pero sin devolver al formulario las listas de una solicitud alterada:
     * las vistas esperan texto y fallarían con 500.
     */
    protected function invalid($request, ValidationException $exception)
    {
        $input = array_filter(Arr::except($request->input(), $this->dontFlash), function ($value) {
            return ! is_array($value);
        });

        return redirect($exception->redirectTo ?? url()->previous())
            ->withInput($input)
            ->withErrors($exception->errors(), $request->input('_error_bag', $exception->errorBag));
    }

    /** Un fallo inesperado se ve como la página 500 del sitio, sin traza, también en modo depuración. */
    protected function prepareResponse($request, Throwable $exception)
    {
        if (! $this->isHttpException($exception)) {
            $exception = new HttpException(500, $exception->getMessage(), $exception);
        }

        return parent::prepareResponse($request, $exception);
    }

    /** JSON de la web: un 5xx solo lleva el texto genérico y el código de soporte. */
    protected function convertExceptionToArray(Throwable $exception)
    {
        $status = $this->isHttpException($exception) ? $exception->getStatusCode() : 500;
        if ($status < 500) {
            return parent::convertExceptionToArray($exception);
        }

        return ['error' => Notice::SERVER, 'idError' => SupportCode::getCurrent()];
    }

    private function renderWebRejection($request, BusinessException $exception)
    {
        $status = $exception->getStatusCode();
        $isFormSubmission = in_array($request->method(), ['POST', 'PUT'], true) && ! $request->expectsJson();
        if ($isFormSubmission && in_array($status, [409, 422, 502], true)) {
            $response = back()->withInput($request->except($this->dontFlash))
                ->withErrors(['general' => $exception->getMessage()]);

            return $status < 500 ? $response : $response->with('serverFailure', Notice::describeServerFailure());
        }
        $body = ['error' => $exception->getMessage()];

        return response()->json($status < 500 ? $body : $body + ['idError' => SupportCode::getCurrent()], $status);
    }
}
