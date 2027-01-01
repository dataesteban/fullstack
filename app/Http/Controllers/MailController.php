<?php

namespace App\Http\Controllers;

use App\Http\Requests\MailRequest;
use App\Mail\ResultMail;
use App\resultadoModel;
use App\Services\ResultMailer;
use App\Services\ResultSheetBuilder;

class MailController extends Controller
{
    public function basic_email(MailRequest $request, ResultMailer $mailer, ResultSheetBuilder $sheets)
    {
        $resultId = $request->input('id_resultado');
        $result = $resultId === null ? null : resultadoModel::find($resultId);
        $sample = $result === null ? null : $sheets->buildSample((int) $result->id_muestra)['sample'];
        $email = $request->input('email');
        $name = $request->input('name');

        $message = new ResultMail($name, $request->input('subject'), $request->file('archivo'), $sample);
        $mailer->send($email, $name, $message);

        return $this->finish('/resultado', "Correo enviado a {$email}.");
    }
}
