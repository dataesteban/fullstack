<?php

namespace App\Mail;

use Illuminate\Http\UploadedFile;
use Illuminate\Mail\Mailable;

/** Correo al cliente con el informe de resultado que el usuario revisó y adjuntó. */
class ResultMail extends Mailable
{
    public $recipientName;
    public $sample;
    private $report;

    /** @param object|null $sample Muestra del resultado, para nombrarla en el mensaje. */
    public function __construct(string $recipientName, string $subject, UploadedFile $report, $sample = null)
    {
        $this->recipientName = $recipientName;
        $this->subject = $subject;
        $this->report = $report;
        $this->sample = $sample;
    }

    public function build()
    {
        return $this->from(config('mail.from.address'), config('mail.from.name'))
            ->view('emails.result')
            ->attach($this->report->getRealPath(), [
                'as' => $this->report->getClientOriginalName(),
                'mime' => 'application/pdf',
            ]);
    }
}
