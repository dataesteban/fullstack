"""Departamentos y municipios guardados para poder registrar sin señal."""


class PlaceCatalog:
    def __init__(self, store, settings):
        self._store = store
        self._settings = settings

    def list_departments(self):
        return self._read().get("departments", [])

    def list_municipalities(self, department_id):
        return self._read().get("municipalities", {}).get(str(department_id), [])

    def find_missing_department(self):
        """Primer departamento sin municipios guardados, o None."""
        return next((row["id_departamento"] for row in self.list_departments()
                     if not self.list_municipalities(row["id_departamento"])), None)

    def save_departments(self, rows):
        self._write(departments=rows)

    def save_municipalities(self, department_id, rows):
        saved = self._read().get("municipalities", {})
        self._write(municipalities={**saved, str(department_id): rows})

    def _read(self):
        """Los identificadores son de cada servidor: lo guardado de otro no sirve."""
        data = self._store.read()
        return data if data.get("server") == self._settings.server_url else {}

    def _write(self, **changes):
        self._store.write({**self._read(), **changes, "server": self._settings.server_url})
