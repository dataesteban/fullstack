<?php

namespace App\Reports;

use App\resultadoModel;
use App\Services\ResultSheetBuilder;
use Dompdf\Dompdf;
use Illuminate\Http\Response;
use Illuminate\Support\Carbon;

/** Informe PDF de un resultado, generado en el servidor. */
class ResultPdf
{
    /** La aplicación guarda en UTC; el informe lleva la hora de Colombia. */
    private const TIMEZONE = 'America/Bogota';

    private $sheets;

    public function __construct(ResultSheetBuilder $sheets)
    {
        $this->sheets = $sheets;
    }

    /** resultado-<id>-<AAAAMMDD>-<HHMM>.pdf */
    public function buildFileName(resultadoModel $result, Carbon $generatedAt): string
    {
        return sprintf('resultado-%d-%s.pdf', $result->id_resultado, $generatedAt->format('Ymd-Hi'));
    }

    public function now(): Carbon
    {
        return Carbon::now(self::TIMEZONE);
    }

    public function renderHtml(resultadoModel $result, Carbon $generatedAt): string
    {
        $data = $this->sheets->buildResult($result)
            + $this->sheets->buildSample((int) $result->id_muestra)
            + ['generatedAt' => $generatedAt];

        return view('reports.result', $data)->render();
    }

    /** Descarga del informe, igual en la web y en la API. */
    public function buildDownload(resultadoModel $result): Response
    {
        $generatedAt = $this->now();
        $fileName = $this->buildFileName($result, $generatedAt);

        return response($this->render($result, $generatedAt), 200, [
            'Content-Type' => 'application/pdf',
            'Content-Disposition' => 'attachment; filename="' . $fileName . '"',
        ]);
    }

    public function render(resultadoModel $result, Carbon $generatedAt): string
    {
        $pdf = new Dompdf([
            'isRemoteEnabled' => false,
            'defaultFont' => 'DejaVu Sans',
            // Por defecto dompdf escribe su caché dentro de vendor, que está versionado
            'fontCache' => storage_path('framework/cache'),
        ]);
        $pdf->loadHtml($this->renderHtml($result, $generatedAt), 'UTF-8');
        $pdf->setPaper('letter');
        $pdf->render();

        return $pdf->output();
    }
}
