"""Almacenamiento de preferencias: la dirección del servidor en config.ini y el resto en el perfil."""

import configparser
import logging
from urllib.parse import urlsplit

from h2olab.core.settings import normalize_server_url
from h2olab.core.storage import JsonFile

SECTION = "server"
KEY = "url"

logger = logging.getLogger("h2olab")


def parse_server_url(text):
    """La dirección completa, o None si lo escrito no es una dirección."""
    written = text.strip()
    try:
        # "http://" solo: al quitarle la barra final se leería como un equipo llamado "http"
        if "://" in written and not urlsplit(written).hostname:
            return None
        url = normalize_server_url(written)
        parts = urlsplit(url)
        # port lanza ValueError si no es un número válido
        _port = parts.port
    except ValueError:
        return None
    valid = (parts.scheme in ("http", "https") and parts.hostname and not parts.netloc.endswith(":")
             and not any(c.isspace() for c in url))
    return url if valid else None


class ConfigStore:
    """Lo que core.settings.Settings lee y escribe, repartido entre dos archivos."""

    def __init__(self, config_path, preferences_path):
        self._config_path = config_path
        self._preferences = JsonFile(str(preferences_path))

    def read(self):
        data = self._preferences.read()
        data.pop("server_url", None)
        url = self._read_parser().get(SECTION, KEY, fallback="").strip()
        if url and parse_server_url(url):
            data["server_url"] = url
        elif url:
            logger.warning("La dirección de config.ini no es válida; se usa la dirección por defecto")
        return data

    def write(self, data):
        preferences = dict(data)
        url = preferences.pop("server_url", None)
        self._preferences.write(preferences)
        if url and url != self.read().get("server_url"):
            self._write_server_url(url)

    def _read_parser(self):
        # Sin interpolación: un % en la dirección se toma tal cual
        parser = configparser.ConfigParser(interpolation=None)
        try:
            # utf-8-sig tolera la marca que agrega el Bloc de notas
            parser.read(self._config_path, encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError, configparser.Error):
            logger.warning("config.ini no se puede leer; se usa la dirección por defecto", exc_info=True)
            return configparser.ConfigParser(interpolation=None)
        return parser

    def _write_server_url(self, url):
        parser = self._read_parser()
        if not parser.has_section(SECTION):
            parser.add_section(SECTION)
        parser.set(SECTION, KEY, url)
        with open(self._config_path, "w", encoding="utf-8") as handle:
            parser.write(handle)


class MemoryStore:
    """La sesión de escritorio no se guarda en disco: al cerrar la app hay que ingresar de nuevo."""

    def __init__(self):
        self._data = {}

    def read(self):
        return dict(self._data)

    def write(self, data):
        self._data = dict(data)

    def remove(self):
        self._data = {}
