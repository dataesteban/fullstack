"""Muestras por enviar, un archivo por muestra en el almacenamiento privado de la app.

El nombre del archivo no cambia aunque cambie la clave de envío (el campo "file" lo recuerda).
Cada archivo se reemplaza de forma atómica (se escribe aparte y se renombra): cerrar la app a la mitad no daña
los demás ni deja uno a medias.
"""

import json
import logging
import os

PENDING = "pending"
REJECTED = "rejected"
_SUFFIX = ".json"
_DAMAGED_SUFFIX = ".damaged"
_REQUIRED = ("key", "server", "user_id", "payload", "form", "captured_at", "state")

logger = logging.getLogger("h2olab")


class QueueStore:
    def __init__(self, folder):
        self._folder = folder

    def save(self, item):
        os.makedirs(self._folder, exist_ok=True)
        path = self._build_path(item.get("file", item["key"]))
        temporary = path + ".tmp"
        descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            json.dump(item, handle)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)

    def find(self, key):
        return next((item for item in self._read_all() if item["key"] == key), None)

    def remove(self, key):
        item = self.find(key)
        if not item:
            return
        try:
            os.remove(self._build_path(item.get("file", key)))
        except FileNotFoundError:
            pass

    def list_items(self, server, user_id):
        """Las de un usuario en un servidor, en el orden en que se capturaron."""
        return [item for item in self.list_server_items(server) if item["user_id"] == user_id]

    def list_server_items(self, server):
        found = [item for item in self._read_all() if item["server"] == server]
        return sorted(found, key=lambda item: (item["captured_at"], item["key"]))

    def count_damaged(self):
        return len(self._list_names(_DAMAGED_SUFFIX))

    def _list_names(self, suffix):
        try:
            return [name for name in os.listdir(self._folder) if name.endswith(suffix)]
        except FileNotFoundError:
            return []

    def _read_all(self):
        items = (self._read(os.path.join(self._folder, name)) for name in self._list_names(_SUFFIX))
        return [item for item in items if item]

    def _build_path(self, name):
        return os.path.join(self._folder, f"{name}{_SUFFIX}")

    def _read(self, path):
        """Un archivo dañado se aparta sin borrarlo y se informa; no detiene a los demás."""
        try:
            with open(path, encoding="utf-8") as handle:
                item = json.load(handle)
            if all(name in item for name in _REQUIRED):
                return item
        except FileNotFoundError:
            return None
        except (ValueError, TypeError):
            pass
        except OSError:
            logger.exception("No se pudo leer una muestra guardada")
            return None
        logger.error("Muestra guardada ilegible: se aparta %s", os.path.basename(path))
        os.replace(path, path + _DAMAGED_SUFFIX)
        return None
