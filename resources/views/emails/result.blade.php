<!doctype html>
<html lang="es">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"></head>
<body style="margin:0;padding:24px 12px;background:#f3f5f8;font-family:Roboto,Arial,sans-serif;color:#111a24;">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:560px;margin:0 auto;background:#ffffff;border:1px solid #d3dae4;border-radius:8px;">
    <tr><td style="padding:16px 24px;background:#002374;color:#ffffff;font-size:20px;font-weight:bold;border-radius:8px 8px 0 0;">h2o-lab</td></tr>
    <tr><td style="padding:24px;font-size:15px;line-height:1.5;">
        <p style="margin:0 0 12px;">Hola, {{ $recipientName }}:</p>
        <p style="margin:0 0 16px;">Adjuntamos en PDF el informe de resultado del análisis de agua.</p>
        @if ($sample !== null)
            <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="border-top:1px solid #d3dae4;border-bottom:1px solid #d3dae4;font-size:14px;margin-bottom:16px;">
                <tr><td style="padding:6px 0;color:#4d5a69;width:40%;">Muestra</td><td style="padding:6px 0;">#{{ $sample->id_muestra }}</td></tr>
                <tr><td style="padding:6px 0;color:#4d5a69;">Punto de muestreo</td><td style="padding:6px 0;">{{ $sample->punto_muestreo }}</td></tr>
                <tr><td style="padding:6px 0;color:#4d5a69;">Fecha de muestreo</td><td style="padding:6px 0;">{{ \App\Presenters\Format::date($sample->fecha_muestreo) }}</td></tr>
            </table>
        @endif
        <p style="margin:0;">Si tiene preguntas sobre el informe, responda este correo.</p>
    </td></tr>
    <tr><td style="padding:12px 24px;border-top:1px solid #d3dae4;font-size:12px;color:#4d5a69;">Laboratorio de calidad del agua H2O-LAB</td></tr>
</table>
</body>
</html>
