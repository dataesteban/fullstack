"""Operaciones de la API de H2O-LAB (contrato en docs/api.md)."""

import json
from urllib.parse import quote

from .errors import ApiError, ResponseTimeout

NOT_FOUND = 404
ROUTE_MISSING = (404, 405)
NO_CONTENT = 204
SEND_KEY_HEADER = "X-Clave-Envio"
RETRY_IS_SAFE = "El servidor tardó en responder. Puede reintentar: no se duplicará."
# Un .xlsx es un archivo ZIP
_EXCEL_SIGNATURE = b"PK\x03\x04"


class LabApi:
    """Arma cada petición con el servidor y el token vigentes y traduce los errores."""

    def __init__(self, transport, settings, session):
        self._transport = transport
        self._settings = settings
        self._session = session

    # Servidor y sesión

    def check_server(self, server_url):
        status, _ = self._transport.send("GET", server_url + "/estado", {"Accept": "application/json"})
        if status != NO_CONTENT:
            raise ApiError("Esa dirección responde, pero no es el servidor de H2O-LAB.", status)

    def log_in(self, email, password):
        return self._call("POST", "/sesion", {"email": email, "password": password})

    def log_out(self, token, server_url=None):
        """server_url permite revocar el token de un servidor que ya no es el de los ajustes."""
        self._call("DELETE", "/sesion", token=token, server_url=server_url)

    def get_profile(self):
        return self._call("GET", "/perfil")

    # Muestras

    def list_samples(self):
        return self._call("GET", "/muestras")

    def get_sample(self, sample_id):
        return self._call("GET", f"/muestras/{sample_id}")

    def save_sample(self, payload, sample_id=None, send_key=None):
        """send_key identifica el formulario: repetirla al reintentar no crea otra muestra."""
        if sample_id is not None or send_key is None:
            return self._save("/muestras", payload, sample_id)
        try:
            return self._call("POST", "/muestras", payload, headers={SEND_KEY_HEADER: send_key})
        except ResponseTimeout as error:
            raise ResponseTimeout(RETRY_IS_SAFE) from error

    def delete_sample(self, sample_id):
        self._call("DELETE", f"/muestras/{sample_id}")

    def find_client_name(self, document):
        """Nombre del cliente registrado con ese documento, o None si es nuevo."""
        try:
            return self._call("GET", f"/clientes/documento/{quote(str(document), safe='')}")["NombreCompleto"]
        except ApiError as error:
            if error.status == NOT_FOUND:
                return None
            raise

    # Ubicaciones

    def list_departments(self):
        return self._call("GET", "/departamentos")

    def list_municipalities(self, department_id):
        return self._call("GET", f"/departamentos/{department_id}/municipios")

    # Resultados

    def list_results(self):
        return self._call("GET", "/resultados")

    def get_result(self, result_id):
        return self._call("GET", f"/resultados/{result_id}")

    def save_result(self, payload, result_id=None):
        return self._save("/resultados", payload, result_id)

    def delete_result(self, result_id):
        self._call("DELETE", f"/resultados/{result_id}")

    def list_result_parameters(self):
        return self._call("GET", "/resultados/parametros")

    def preview_irca(self, values):
        """IRCA de lo escrito sin guardar, o None si el servidor aún no ofrece la vista previa."""
        try:
            return self._call("POST", "/resultados/vista-previa", values)
        except ApiError as error:
            if error.status in ROUTE_MISSING:
                return None
            raise

    def export_results(self):
        """Contenido del archivo de Excel."""
        status, body = self._send("GET", "/resultados/excel", None, self._session.token)
        if status >= 400:
            raise _build_error(status, body)
        if not body.startswith(_EXCEL_SIGNATURE):
            raise ApiError("El servidor no devolvió un archivo de Excel. No se guardó nada.", status)
        return body

    # Módulos administrativos

    def list_records(self, path):
        return self._call("GET", f"/{path}")

    def save_record(self, path, payload, record_id=None):
        return self._save(f"/{path}", payload, record_id)

    def delete_record(self, path, record_id):
        self._call("DELETE", f"/{path}/{record_id}")

    def set_user_status(self, user_id, status):
        return self._call("PATCH", f"/usuarios/{user_id}/estado", {"estado": status})

    def _save(self, path, payload, record_id):
        if record_id is None:
            return self._call("POST", path, payload)
        return self._call("PUT", f"{path}/{record_id}", payload)

    def _call(self, method, path, payload=None, token=None, headers=None, server_url=None):
        status, body = self._send(method, path, payload, token or self._session.token, headers, server_url)
        if status >= 400:
            raise _build_error(status, body)
        if not body:
            return None
        try:
            return json.loads(body.decode("utf-8"))["data"]
        except (ValueError, KeyError, TypeError) as error:
            raise ApiError("El servidor respondió algo que la app no entiende.", status) from error

    def _send(self, method, path, payload, token, extra_headers=None, server_url=None):
        headers = {"Accept": "application/json", **(extra_headers or {})}
        body = None
        if payload is not None:
            headers["Content-Type"] = "application/json"
            body = json.dumps(payload).encode("utf-8")
        if token:
            headers["Authorization"] = f"Bearer {token}"
        return self._transport.send(method, (server_url or self._settings.server_url) + "/api" + path, headers, body)


def _build_error(status, body):
    try:
        data = json.loads(body.decode("utf-8"))
        return ApiError(data["mensaje"], status, data.get("errores"), data.get("idError", ""))
    except (ValueError, KeyError, TypeError, AttributeError):
        return ApiError("El servidor respondió con un error.", status)
