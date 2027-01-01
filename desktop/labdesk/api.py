"""Operaciones que solo pide el escritorio, sobre el mismo cliente del móvil."""

from h2olab.core.api import ROUTE_MISSING, LabApi, _build_error
from h2olab.core.errors import ApiError

REPORT_UNAVAILABLE = "El informe PDF todavía no está disponible en el servidor."
_PDF_SIGNATURE = b"%PDF"


class DesktopApi(LabApi):
    def get_report(self, result_id):
        """Contenido del informe PDF de un resultado (contrato en docs/api.md)."""
        status, body = self._send("GET", f"/resultados/{result_id}/informe", None, self._session.token)
        if status == 200 and body.startswith(_PDF_SIGNATURE):
            return body
        if status == 401:
            raise ApiError("La sesión terminó.", status)
        if status in ROUTE_MISSING:
            # También es 404 cuando el resultado ya no existe: se distingue consultándolo
            self.get_result(result_id)
            raise ApiError(REPORT_UNAVAILABLE, status)
        if status >= 400:
            # El mismo formato de error del resto de la API: motivo o código de soporte
            raise _build_error(status, body)
        raise ApiError("No se pudo generar el informe.")
