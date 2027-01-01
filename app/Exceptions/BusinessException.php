<?php

namespace App\Exceptions;

use Symfony\Component\HttpKernel\Exception\HttpException;

/** Rechazo de una regla del negocio. Su mensaje está en español y se puede mostrar al usuario. */
class BusinessException extends HttpException
{
}
