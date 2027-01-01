"""Muestras: estado de análisis, búsqueda y formulario por pasos."""

import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

from .formats import fold_text, format_time

FILTER_ALL = "todas"
FILTER_PENDING = "pendientes"
FILTER_WITH_RESULT = "resultado"
FILTER_UNSUITABLE = "no-aptas"
FILTERS = (
    (FILTER_ALL, "Todas"),
    (FILTER_PENDING, "Pendientes"),
    (FILTER_WITH_RESULT, "Con resultado"),
    (FILTER_UNSUITABLE, "No aptas"),
)
_MATCHERS = {
    FILTER_ALL: lambda sample: True,
    FILTER_PENDING: lambda sample: sample["result"] is None,
    FILTER_WITH_RESULT: lambda sample: sample["result"] is not None,
    FILTER_UNSUITABLE: lambda sample: (sample["result"] or {}).get("resultado") == "NO APTO",
}

SAMPLE_TYPES = ("Simple", "Compuesta", "Integrada")
STEP_CLIENT, STEP_PLACE, STEP_CONFIRM = range(3)
STEP_NAMES = ("Cliente", "Lugar", "Confirmar")
COORDINATE_FIELDS = ("latitud", "longitud", "altitud")
OPTIONAL_FIELDS = (
    ("Observaciones", "Observaciones"), ("Caudal", "Caudal"), ("Temperatura", "Temperatura"),
    ("PH", "pH en campo"), ("Conductividad", "Conductividad en campo"), ("Volumen", "Volumen"),
    ("Tiempo", "Tiempo"),
)
_STEP_FIELDS = (
    ("documento", "NombreCompleto", "punto_muestreo"),
    ("id_departamento", "id_municipio", "direccion") + COORDINATE_FIELDS,
    ("tipo_muestra", "fecha_muestreo", "hora_muestreo", "fecha_rrecepcion", "hora_rrecepcion")
    + tuple(name for name, _ in OPTIONAL_FIELDS),
)
_REQUIRED_MESSAGES = {
    "documento": "Escriba el documento del cliente.",
    "punto_muestreo": "Escriba el punto de muestreo.",
    "id_departamento": "Elija el departamento.",
    "id_municipio": "Elija el municipio.",
    "direccion": "Escriba la dirección.",
    "latitud": "Falta la latitud.",
    "longitud": "Falta la longitud.",
    "altitud": "Falta la altitud.",
}
MAX_DOCUMENT = 2147483647
# Fecha y hora que la app pone sola mientras la persona no las cambie
_MOMENT_FIELDS = (("fecha_muestreo", "fecha_rrecepcion"), ("hora_muestreo", "hora_rrecepcion"))
_MOMENT_FORMATS = ("%Y-%m-%d", "%H:%M")


def build_overview(samples, results):
    """Cada muestra con su resultado más reciente en la clave 'result' (None si está pendiente)."""
    latest = {}
    for result in sorted(results, key=lambda item: item["id_resultado"]):
        latest[result["id_muestra"]] = result
    return [{**sample, "result": latest.get(sample["id_muestra"])} for sample in samples]


def load_overview(api):
    """Muestras con su resultado; las dos consultas son independientes y van a la vez."""
    with ThreadPoolExecutor(max_workers=2) as pool:
        sample_list = pool.submit(api.list_samples)
        result_list = pool.submit(api.list_results)
        return build_overview(sample_list.result(), result_list.result())


def filter_samples(samples, state=FILTER_ALL, search=""):
    needle = fold_text(search.strip())
    return [sample for sample in samples if _MATCHERS[state](sample) and needle in _describe_for_search(sample)]


def _describe_for_search(sample):
    keys = ("id_muestra", "documento", "punto_muestreo", "NombreCompleto")
    return fold_text(" ".join(str(sample.get(key) or "") for key in keys))


def find_step(field):
    """Paso del formulario donde se corrige un campo."""
    return next((step for step, fields in enumerate(_STEP_FIELDS) if field in fields), STEP_CONFIRM)


class SampleDraft:
    """Lo escrito en el formulario; sobrevive al ir atrás y entre pasos."""

    def __init__(self, data, sample_id=None, client_name=None):
        self.data = data
        self.sample_id = sample_id
        self.step = STEP_CLIENT
        # Nombre del cliente ya registrado y documento consultado
        self.client_name = client_name
        # Ubicación: aviso del GPS y si se escribe a mano
        self.gps_message = None
        self.gps_manual = False
        self.checked_document = str(data["documento"]) if client_name else None
        # Identifica el envío de una muestra nueva; los reintentos repiten la misma
        self.send_key = str(uuid.uuid4()) if sample_id is None else None
        self._automatic = set()

    @classmethod
    def create_new(cls, last_place=(None, None), now=None):
        now = now or datetime.now()
        data = {name: "" for fields in _STEP_FIELDS for name in fields}
        data["id_departamento"], data["id_municipio"] = last_place
        data["tipo_muestra"] = SAMPLE_TYPES[0]
        draft = cls(data)
        draft._automatic = {name for names in _MOMENT_FIELDS for name in names}
        draft.refresh_moment(now)
        return draft

    @classmethod
    def create_from_sample(cls, sample):
        data = {name: _read_value(sample, name) for fields in _STEP_FIELDS for name in fields}
        data["NombreCompleto"] = ""
        for name in ("hora_muestreo", "hora_rrecepcion"):
            data[name] = format_time(data[name])
        return cls(data, sample["id_muestra"], sample.get("NombreCompleto"))

    @property
    def is_new_client(self):
        document = str(self.data["documento"])
        return self.checked_document == document and self.client_name is None

    def refresh_moment(self, now=None):
        """Pone la fecha y la hora actuales donde nadie las haya cambiado."""
        now = now or datetime.now()
        for names, pattern in zip(_MOMENT_FIELDS, _MOMENT_FORMATS):
            for name in self._automatic.intersection(names):
                self.data[name] = now.strftime(pattern)

    def freeze_moment(self):
        """Al enviar, lo confirmado queda fijo: un reintento debe mandar los mismos datos."""
        self._automatic = set()

    def renew_key(self):
        self.send_key = str(uuid.uuid4())

    def set_value(self, name, value):
        self.data[name] = value
        self._automatic.discard(name)
        if name == "documento" and str(value) != self.checked_document:
            self.checked_document = None
            self.client_name = None
        if name == "id_departamento":
            self.data["id_municipio"] = None

    def set_client(self, document, name):
        """Respuesta de la consulta del documento; se ignora si ya se escribió otro."""
        if str(self.data["documento"]) == str(document):
            self.checked_document = str(document)
            self.client_name = name

    def validate_step(self, step):
        """Errores por campo de lo que se puede saber sin ir al servidor."""
        errors = {}
        for name in _STEP_FIELDS[step]:
            if name in _REQUIRED_MESSAGES and not str(self.data[name] or "").strip():
                errors[name] = _REQUIRED_MESSAGES[name]
        if step == STEP_CLIENT:
            self._validate_client(errors)
        return errors

    def build_payload(self):
        payload = {name: _clean(value) for name, value in self.data.items()}
        if not self.is_new_client:
            del payload["NombreCompleto"]
        return payload

    def _validate_client(self, errors):
        document = str(self.data["documento"]).strip()
        if document and not (document.isascii() and document.isdigit() and 0 < int(document) <= MAX_DOCUMENT):
            errors["documento"] = "El documento es un número sin puntos ni letras."
        if self.is_new_client and not str(self.data["NombreCompleto"]).strip():
            errors["NombreCompleto"] = "Este cliente es nuevo: escriba su nombre."


def _read_value(sample, name):
    value = sample.get(name)
    return "" if value is None else value


def _clean(value):
    return value.strip() if isinstance(value, str) else value
