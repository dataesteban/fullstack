"""Preferencias del teléfono: servidor, tema y último lugar de muestreo."""

from urllib.parse import urlsplit

DEFAULT_SERVER = "http://127.0.0.1:8000"
DEFAULT_PORT = 8000


def normalize_server_url(text):
    """Completa lo que se digita en el teléfono: basta la IP del PC."""
    value = text.strip().rstrip("/")
    if not value:
        return DEFAULT_SERVER
    if "://" in value:
        return value
    value = "http://" + value
    parts = urlsplit(value)
    if ":" not in parts.netloc:
        value = f"{parts.scheme}://{parts.netloc}:{DEFAULT_PORT}{parts.path}"
    return value


class Settings:
    def __init__(self, store):
        self._store = store
        self._data = store.read()

    @property
    def server_url(self):
        return self._data.get("server_url", DEFAULT_SERVER)

    @property
    def theme(self):
        return "dark" if self._data.get("theme") == "dark" else "light"

    @property
    def last_place(self):
        """(id_departamento, id_municipio) de la última muestra registrada en el teléfono."""
        return self._data.get("department_id"), self._data.get("municipality_id")

    def save_server_url(self, text):
        self._save(server_url=normalize_server_url(text))

    def save_theme(self, theme):
        self._save(theme=theme)

    def save_last_place(self, department_id, municipality_id):
        self._save(department_id=department_id, municipality_id=municipality_id)

    def _save(self, **changes):
        self._data.update(changes)
        self._store.write(self._data)
