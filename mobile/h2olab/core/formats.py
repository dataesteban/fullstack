"""Formatos de presentación en español."""

import unicodedata


def format_date(value):
    """AAAA-MM-DD como DD/MM/AAAA; si no tiene ese formato se deja igual."""
    parts = str(value or "")[:10].split("-")
    if len(parts) != 3 or len(parts[0]) != 4:
        return str(value or "")
    return "/".join(reversed(parts))


def format_time(value):
    return str(value or "")[:5]


def format_number(value):
    """Coma decimal y sin ceros de sobra."""
    number = parse_number(value)
    if number is None:
        return str(value or "")
    text = f"{number:.4f}".rstrip("0").rstrip(".")
    return text.replace(".", ",")


def parse_number(value):
    """Número escrito con punto o coma, o None si no lo es."""
    try:
        number = float(str(value).strip().replace(",", "."))
    except (TypeError, ValueError):
        return None
    return number if number == number and abs(number) != float("inf") else None


def fold_text(value):
    """Texto en minúsculas y sin tildes, para buscar."""
    decomposed = unicodedata.normalize("NFD", str(value or "").lower())
    return "".join(char for char in decomposed if not unicodedata.combining(char))
