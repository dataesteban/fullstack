// Reglas del adjunto del correo, sin DOM para poder probarlas con node.
const REPORT_NAME = /^resultado-(\d+)-\d{8}-\d{4}\.pdf$/i;
const ONLY_PDF = 'Solo se permiten archivos PDF.';
const TOO_LARGE = 'El archivo pesa más de 2 MB. Adjunte uno más liviano.';

/** Mensaje de error del archivo elegido, o vacío. El servidor vuelve a mirar el contenido. */
function checkAttachment(file, maximumBytes) {
    if (!/\.pdf$/i.test(file.name) || file.size === 0) {
        return ONLY_PDF;
    }

    return file.size > maximumBytes ? TOO_LARGE : '';
}

/** Id del resultado que dice el nombre del informe, si no es el que se está enviando; null en otro caso. */
function findForeignResultId(fileName, resultId) {
    const match = REPORT_NAME.exec(fileName);
    if (!match || !resultId || Number(match[1]) === Number(resultId)) {
        return null;
    }

    return Number(match[1]);
}

function formatSize(bytes) {
    if (bytes < 1024 * 1024) {
        return `${Math.max(1, Math.round(bytes / 1024))} KB`;
    }

    return `${(bytes / (1024 * 1024)).toFixed(1).replace('.', ',')} MB`;
}

module.exports = { checkAttachment, findForeignResultId, formatSize };
