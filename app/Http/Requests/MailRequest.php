<?php

namespace App\Http\Requests;

/** Envío de un resultado por correo desde la web. */
class MailRequest extends AppFormRequest
{
    /** 2 MB: el límite de subida de PHP por defecto, así funciona sin configurar el servidor. */
    public const MAX_ATTACHMENT_KILOBYTES = 2048;

    private const TOO_LARGE = 'El archivo pesa más de 2 MB. Adjunte uno más liviano.';
    private const ONLY_PDF = 'Solo se permiten archivos PDF.';

    public function rules()
    {
        return [
            'name' => 'required|string|max:100',
            'email' => 'required|email|max:100',
            'subject' => 'required|string|max:150',
            // mimetypes mira el contenido del archivo, no su extensión
            'archivo' => 'bail|required|file|mimetypes:application/pdf|max:' . self::MAX_ATTACHMENT_KILOBYTES,
            'id_resultado' => 'nullable|integer|between:1,2147483647',
        ];
    }

    public function messages()
    {
        return [
            'archivo.mimetypes' => self::ONLY_PDF,
            'archivo.max' => self::TOO_LARGE,
            'archivo.uploaded' => self::TOO_LARGE,
        ];
    }
}
