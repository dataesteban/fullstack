"""Archivos JSON en el almacenamiento privado de la app."""

import json
import os


class JsonFile:
    def __init__(self, path):
        self._path = path

    def read(self):
        """Contenido guardado, o un diccionario vacío si no existe o está dañado."""
        try:
            with open(self._path, encoding="utf-8") as handle:
                data = json.load(handle)
        except (OSError, ValueError):
            return {}
        return data if isinstance(data, dict) else {}

    def write(self, data):
        os.makedirs(os.path.dirname(self._path), exist_ok=True)
        temporary = self._path + ".tmp"
        descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            json.dump(data, handle)
        os.replace(temporary, self._path)

    def remove(self):
        try:
            os.remove(self._path)
        except FileNotFoundError:
            pass
