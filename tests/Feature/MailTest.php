<?php

namespace Tests\Feature;

use App\Mail\ResultMail;
use App\Services\ResultService;
use Illuminate\Http\UploadedFile;
use Illuminate\Support\Facades\Log;
use Illuminate\Support\Facades\Mail;
use Tests\DatabaseTestCase;

/** Envío del informe por correo. Nunca sale un correo real: Mail::fake() o el transporte en memoria. */
class MailTest extends DatabaseTestCase
{
    private const PDF_CONTENT = "%PDF-1.4\n1 0 obj << /Type /Catalog >> endobj\ntrailer << /Root 1 0 R >>\n%%EOF\n";
    private const ONLY_PDF = 'Solo se permiten archivos PDF.';
    private const TOO_LARGE = 'El archivo pesa más de 2 MB. Adjunte uno más liviano.';

    private $temporaryFiles = [];

    protected function tearDown(): void
    {
        array_map('unlink', array_filter($this->temporaryFiles, 'is_file'));

        parent::tearDown();
    }

    public function testAPdfIsSentToTheRecipientAndTheUserSeesTheConfirmation()
    {
        Mail::fake();

        $this->actingAs($this->createUser(self::ADMINISTRATIVE))
            ->post('/sendbasicemail', $this->mailData($this->file('resultado.pdf', self::PDF_CONTENT)))
            ->assertRedirect('/resultado')
            ->assertSessionHas('status', 'Correo enviado a prueba@example.com.');

        Mail::assertSent(ResultMail::class, function (ResultMail $mail) {
            return $mail->hasTo('prueba@example.com');
        });
    }

    public function testThePageThatSendsInTheBackgroundGetsJsonAndNoLeftoverNotice()
    {
        Mail::fake();

        $this->actingAs($this->createUser(self::ADMINISTRATIVE))
            ->postJson('/sendbasicemail', $this->mailData($this->file('r.pdf', self::PDF_CONTENT)))
            ->assertOk()
            ->assertJson(['message' => 'Correo enviado a prueba@example.com.'])
            ->assertSessionMissing('status');
    }

    public function testTheMessageCarriesTheAttachmentTheSenderAndTheSample()
    {
        config(['mail.from.address' => 'h2olab@example.com', 'mail.from.name' => 'PRUEBA Lab']);
        $user = $this->createUser(self::ADMINISTRATIVE);
        $sampleId = $this->createSample(['punto_muestreo' => 'PRUEBA tanque']);
        $result = app(ResultService::class)->create(
            ['id_muestra' => $sampleId, 'fecha_resultado' => '2026-12-31', 'ecoli' => '0'],
            $user->id
        );

        $this->actingAs($user)->post('/sendbasicemail', $this->mailData(
            $this->file('resultado-1-20261231-1611.pdf', self::PDF_CONTENT),
            ['id_resultado' => $result->id_resultado, 'name' => '<b>PRUEBA</b>']
        ))->assertRedirect('/resultado');

        $message = app('mailer')->getSwiftMailer()->getTransport()->messages()->first();
        $this->assertSame(['h2olab@example.com' => 'PRUEBA Lab'], $message->getFrom());
        $this->assertStringContainsString('PRUEBA tanque', $message->getBody());
        $this->assertStringContainsString('&lt;b&gt;PRUEBA&lt;/b&gt;', $message->getBody());
        $attachment = collect($message->getChildren())->first(function ($part) {
            return $part instanceof \Swift_Attachment;
        });
        $this->assertSame('resultado-1-20261231-1611.pdf', $attachment->getFilename());
        $this->assertSame('application/pdf', $attachment->getContentType());
        $this->assertSame(self::PDF_CONTENT, $attachment->getBody());
    }

    public function rejectedFiles(): array
    {
        return [
            'texto con extensión pdf' => ['falso.pdf', 'esto no es un PDF'],
            'imagen con extensión pdf' => ['foto.pdf', "\x89PNG\r\n\x1a\n" . str_repeat("\0", 64)],
            'vacío' => ['vacio.pdf', ''],
            'hoja de cálculo' => ['datos.xlsx', "PK\x03\x04" . str_repeat("\0", 64)],
        ];
    }

    /** @dataProvider rejectedFiles */
    public function testOnlyRealPdfContentIsAccepted(string $name, string $content)
    {
        Mail::fake();

        $this->actingAs($this->createUser(self::ADMIN))
            ->post('/sendbasicemail', $this->mailData($this->file($name, $content)))
            ->assertSessionHasErrors(['archivo' => self::ONLY_PDF]);

        Mail::assertNothingSent();
    }

    public function testAttachmentsOverTwoMegabytesAreRejected()
    {
        Mail::fake();
        $content = self::PDF_CONTENT . str_repeat(' ', 2048 * 1024);

        $this->actingAs($this->createUser(self::ADMIN))
            ->post('/sendbasicemail', $this->mailData($this->file('grande.pdf', $content)))
            ->assertSessionHasErrors(['archivo' => self::TOO_LARGE]);

        Mail::assertNothingSent();
    }

    public function testAnUploadRefusedByPhpSaysTheSameAboutTheSize()
    {
        $file = new UploadedFile($this->writeTemporary(self::PDF_CONTENT), 'r.pdf', null, UPLOAD_ERR_INI_SIZE, true);

        $this->actingAs($this->createUser(self::ADMIN))
            ->post('/sendbasicemail', $this->mailData($file))
            ->assertSessionHasErrors(['archivo' => self::TOO_LARGE]);
    }

    public function testAnUnreachableMailServerIsReportedWithoutServerErrorOrDetails()
    {
        config([
            'mail.default' => 'smtp', 'mail.mailers.smtp.host' => '127.0.0.1', 'mail.mailers.smtp.port' => 1,
            'mail.mailers.smtp.encryption' => null, 'mail.mailers.smtp.timeout' => 3,
        ]);
        Log::spy();
        $user = $this->createUser(self::ADMIN);

        $this->actingAs($user)->from('/contactoForm/1')
            ->post('/sendbasicemail', $this->mailData($this->file('r.pdf', self::PDF_CONTENT)))
            ->assertRedirect('/contactoForm/1')
            ->assertSessionHasErrors('general');
        $this->assertStringNotContainsString('127.0.0.1', session('errors')->first('general'));
        $this->assertSame('PRUEBA', session()->getOldInput('name'));

        $this->actingAs($user)
            ->postJson('/sendbasicemail', $this->mailData($this->file('r.pdf', self::PDF_CONTENT)))
            ->assertStatus(502)
            ->assertJsonStructure(['error']);

        Log::shouldHaveReceived('error')->twice();
    }

    private function mailData(UploadedFile $file, array $overrides = []): array
    {
        return $overrides + [
            'name' => 'PRUEBA', 'email' => 'prueba@example.com', 'subject' => 'PRUEBA asunto', 'archivo' => $file,
        ];
    }

    /** Archivo real en disco: los de UploadedFile::fake() deducen el tipo por la extensión. */
    private function file(string $name, string $content): UploadedFile
    {
        return new UploadedFile($this->writeTemporary($content), $name, null, null, true);
    }

    private function writeTemporary(string $content): string
    {
        $path = tempnam(sys_get_temp_dir(), 'mail');
        file_put_contents($path, $content);
        $this->temporaryFiles[] = $path;

        return $path;
    }
}
