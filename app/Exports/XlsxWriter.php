<?php

namespace App\Exports;

use RuntimeException;
use ZipArchive;

/** Escribe un libro .xlsx de una hoja sin dependencias externas (usa ext-zip). */
class XlsxWriter
{
    public const MIME_TYPE = self::CONTENT_PREFIX . 'sheet';
    private const XML_HEADER = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>';
    private const OFFICE_NS = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships';
    private const PACKAGE_NS = 'http://schemas.openxmlformats.org/package/2006/relationships';
    private const SHEET_NS = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main';
    private const CONTENT_PREFIX = 'application/vnd.openxmlformats-officedocument.spreadsheetml.';

    /**
     * Devuelve la ruta de un archivo temporal; quien lo pide lo borra.
     *
     * Los textos van como inlineStr, así Excel nunca los interpreta como fórmulas.
     */
    public function write(array $rows): string
    {
        $path = tempnam(sys_get_temp_dir(), 'xlsx');
        $zip = new ZipArchive();
        if ($zip->open($path, ZipArchive::OVERWRITE) !== true) {
            throw new RuntimeException('No fue posible crear el archivo de Excel.');
        }
        foreach ($this->buildParts($rows) as $name => $content) {
            $zip->addFromString($name, self::XML_HEADER . $content);
        }
        $zip->close();

        return $path;
    }

    private function buildParts(array $rows): array
    {
        return [
            '[Content_Types].xml' => '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                . '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                . '<Default Extension="xml" ContentType="application/xml"/>'
                . '<Override PartName="/xl/workbook.xml" ContentType="' . self::CONTENT_PREFIX . 'sheet.main+xml"/>'
                . '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="' . self::CONTENT_PREFIX . 'worksheet+xml"/>'
                . '</Types>',
            '_rels/.rels' => $this->buildRelationship('officeDocument', 'xl/workbook.xml'),
            'xl/workbook.xml' => '<workbook xmlns="' . self::SHEET_NS . '" xmlns:r="' . self::OFFICE_NS . '">'
                . '<sheets><sheet name="Resultados" sheetId="1" r:id="rId1"/></sheets></workbook>',
            'xl/_rels/workbook.xml.rels' => $this->buildRelationship('worksheet', 'worksheets/sheet1.xml'),
            'xl/worksheets/sheet1.xml' => '<worksheet xmlns="' . self::SHEET_NS . '"><sheetData>'
                . implode('', array_map([$this, 'buildRow'], $rows))
                . '</sheetData></worksheet>',
        ];
    }

    private function buildRelationship(string $type, string $target): string
    {
        return '<Relationships xmlns="' . self::PACKAGE_NS . '"><Relationship Id="rId1" Type="'
            . self::OFFICE_NS . '/' . $type . '" Target="' . $target . '"/></Relationships>';
    }

    private function buildRow(array $cells): string
    {
        return '<row>' . implode('', array_map([$this, 'buildCell'], $cells)) . '</row>';
    }

    private function buildCell($value): string
    {
        if (is_int($value) || is_float($value)) {
            return '<c><v>' . $value . '</v></c>';
        }
        // XML 1.0 no admite caracteres de control
        $text = preg_replace('/[\x00-\x08\x0B\x0C\x0E-\x1F]/', '', (string) $value);

        return '<c t="inlineStr"><is><t>' . htmlspecialchars($text, ENT_XML1 | ENT_QUOTES, 'UTF-8') . '</t></is></c>';
    }
}
