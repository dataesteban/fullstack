"""Resultados: valores medidos y cómo se muestran. El IRCA lo calcula siempre el servidor."""

from collections import namedtuple

from .formats import format_number, parse_number

Level = namedtuple("Level", "key label icon")

PENDING = Level("pending", "Pendiente", "clock-outline")
NOT_CALCULATED = Level("pending", "Sin calcular", "clipboard-check-outline")
LEVELS = {
    "sin riesgo": Level("none", "Sin riesgo", "check-circle-outline"),
    "bajo": Level("low", "Riesgo bajo", "information-outline"),
    "medio": Level("medium", "Riesgo medio", "alert-outline"),
    "alto": Level("high", "Riesgo alto", "alert-octagon-outline"),
    "inviable sanitariamente": Level("unviable", "Inviable sanitariamente", "cancel"),
}
# Límite superior y nivel de cada tramo de la regla, con su ancho real
# Estado de un valor según la vista previa del servidor: (texto, icono, color)
PARAMETER_STATES = {
    "cumple": ("Cumple", "check-circle-outline", "none"),
    "no_cumple": ("No cumple", "close-circle-outline", "high"),
    "invalido": ("Escriba un número", "alert-circle-outline", "high"),
}
RULER_SEGMENTS = ((5, "none"), (14, "low"), (35, "medium"), (80, "high"), (100, "unviable"))
# Tope del dibujo de cada escala; no es un límite de la norma
_SCALES = {"turbiedad": 8, "color": 40, "ph": 14, "cloro": 3, "coliformes": 20, "ecoli": 20, "conductividad": 1500}


def describe_level(result):
    """Nivel de un resultado, o Pendiente si la muestra no lo tiene."""
    if result is None:
        return PENDING
    return LEVELS.get(result.get("nivel_riesgo"), NOT_CALCULATED)


def describe_verdict(result):
    return {"APTO": "Apta para consumo", "NO APTO": "No apta para consumo"}.get(result.get("resultado"), "Sin veredicto")


def get_unit(parameter):
    unit = str(parameter.get("Unidad_medida") or "")
    # El pH no tiene unidad; la base guarda "PH"
    return "" if unit.lower() == "ph" else unit


def describe_limit(parameter):
    minimum, maximum = _read_limits(parameter)
    if minimum is None or maximum is None:
        return "Sin límite válido"
    unit = f" {get_unit(parameter)}" if get_unit(parameter) else ""
    if maximum == 0:
        return "0" + unit
    if minimum == 0:
        return f"hasta {format_number(maximum)}{unit}"
    return f"{format_number(minimum)} a {format_number(maximum)}{unit}"


def locate_on_scale(parameter, value):
    """(inicio, ancho, marca) de la franja aceptable en fracciones de 0 a 1, o None."""
    minimum, maximum = _read_limits(parameter)
    if minimum is None or maximum is None:
        return None
    scale = _SCALES.get(parameter.get("nom_bd"), max(1, maximum * 2))

    def to_fraction(number):
        return min(1.0, max(0.0, number / scale))

    number = parse_number(value)
    start = to_fraction(minimum)
    width = max(0.0, to_fraction(maximum) - start)
    return start, width, None if number is None else to_fraction(number)


def build_payload(values, date, sample_id=None):
    """Entrada de la API. Al editar, un valor vacío se borra y uno que no se envía se conserva."""
    payload = {key: str(value).strip() for key, value in values.items()}
    payload["fecha_resultado"] = date
    if sample_id is not None:
        payload["id_muestra"] = sample_id
    return payload


def _read_limits(parameter):
    return parse_number(parameter.get("minimo")), parse_number(parameter.get("maximo"))
