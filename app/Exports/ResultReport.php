<?php

namespace App\Exports;

use App\Irca\RiskLevel;
use App\resultadoModel;
use Symfony\Component\HttpFoundation\BinaryFileResponse;

/** Descarga de todos los resultados en Excel, usada por la web y la API. */
class ResultReport
{
    /** Encabezado => columna consultada */
    private const COLUMNS = [
        'Consecutivo Muestra' => 'resultado.id_muestra',
        'Fecha Resultado' => 'resultado.fecha_resultado',
        'Fecha Recepcion' => 'muestra.fecha_rrecepcion',
        'Documento' => 'muestra.documento',
        'Nombre Completo' => 'usuario_cliente.NombreCompleto',
        'Punto Muestreo' => 'muestra.punto_muestreo',
        'Correo' => 'usuario_cliente.Correo',
        'Telefono' => 'usuario_cliente.Telefono',
        'Conductividad' => 'resultado.conductividad',
        'Cloro residual' => 'resultado.cloro',
        'Turbiedad' => 'resultado.turbiedad',
        'Color' => 'resultado.color',
        'Coliformes' => 'resultado.coliformes',
        'E. coli' => 'resultado.ecoli',
        'pH' => 'resultado.ph',
        'IRCA (%)' => 'resultado.irca',
        'Nivel de riesgo' => 'resultado.nivel_riesgo',
        'Resultado' => 'resultado.resultado',
    ];

    private $writer;

    public function __construct(XlsxWriter $writer)
    {
        $this->writer = $writer;
    }

    public function download(): BinaryFileResponse
    {
        $rows = resultadoModel::leftJoin('muestra', 'resultado.id_muestra', '=', 'muestra.id_muestra')
            ->leftJoin('usuario_cliente', 'muestra.documento', '=', 'usuario_cliente.documento')
            ->orderBy('resultado.id_resultado', 'desc')
            ->select(array_values(self::COLUMNS))
            ->toBase()
            ->get()
            ->map(function ($row) {
                // Como número para que Excel pueda promediar y filtrar
                $row->irca = $row->irca === null ? null : (float) $row->irca;
                $row->nivel_riesgo = $row->nivel_riesgo ?? RiskLevel::NOT_CALCULATED;

                return array_values((array) $row);
            })
            ->all();

        $path = $this->writer->write(array_merge([array_keys(self::COLUMNS)], $rows));

        return response()->download($path, 'Resultados.xlsx', ['Content-Type' => XlsxWriter::MIME_TYPE])
            ->deleteFileAfterSend();
    }
}
