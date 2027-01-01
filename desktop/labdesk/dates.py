"""Fechas y horas como se escriben en los formularios."""

from datetime import datetime

from h2olab.core.formats import format_date

DATE_ERROR = "Escriba la fecha como DD/MM/AAAA."
TIME_ERROR = "Escriba la hora como HH:MM, de 00:00 a 23:59."


def show_date(value):
    return format_date(value)


def parse_date(text):
    """DD/MM/AAAA como AAAA-MM-DD, o None si no es una fecha real."""
    try:
        parsed = datetime.strptime(text.strip(), "%d/%m/%Y")
    except ValueError:
        return None
    return parsed.strftime("%Y-%m-%d") if parsed.year >= 1900 else None


def parse_time(text):
    try:
        return datetime.strptime(text.strip(), "%H:%M").strftime("%H:%M")
    except ValueError:
        return None
