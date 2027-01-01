"""Doble de la API en memoria, con las formas de respuesta de docs/api.md."""

import json
import re
from urllib.parse import unquote, urlsplit

from h2olab.core.errors import ConnectionFailed, ResponseTimeout

PARAMETERS = [
    ("cloro", "Cloro residual libre", "mg/L", "0.3", "2.0", 15),
    ("turbiedad", "Turbiedad", "UNT", "0", "2", 15),
    ("color", "Color aparente", "UPC", "0", "15", 6),
    ("ph", "pH", "PH", "6.5", "9.0", 1.5),
    ("coliformes", "Coliformes totales", "UFC/100 mL", "0", "0", 15),
    ("ecoli", "Escherichia coli", "UFC/100 mL", "0", "0", 25),
    ("conductividad", "Conductividad", "uS/cm", "0", "1000", None),
]
MUNICIPALITIES = {1: ["Chía", "Cajicá", "Soacha", "Zipaquirá"], 2: ["Medellín", "Envigado", "Itagüí"]}
USERS = {
    "admin@prueba.test": (1, "PRUEBA Ana Admin", 0),
    "segundo@prueba.test": (2, "PRUEBA Beto Segundo", 1),
    "administrativo@prueba.test": (3, "PRUEBA Carla Campo", 2),
}
PASSWORD = "clave-prueba-1"


class FakeServer:
    """Se usa como transporte de LabApi."""

    def __init__(self, with_preview=True):
        self.with_preview = with_preview
        self.offline = False
        self.calls = []
        self.urls = []
        self.fail_next = {}
        # Peticiones que se atienden pero cuya respuesta no alcanza a llegar
        self.slow_next = set()
        self.excel = b"PK\x03\x04-excel-de-prueba"
        self.submissions = {}
        self.tokens = {}
        self.users = [{"id": i, "name": n, "email": e, "Tipo_usuario": r, "estado": 0}
                      for e, (i, n, r) in USERS.items()]
        self.clients = [{"idCliente": 1, "documento": 1020, "NombreCompleto": "PRUEBA Acueducto El Roble",
                         "Genero": None, "Correo": None, "Telefono": None}]
        self.supervisors = []
        self.parameters = [
            {"id_parametro": i, "nom_bd": key, "Nom_parametro": name, "Unidad_medida": unit, "metodo": "Método",
             "minimo": low, "maximo": high, "puntaje_irca": score}
            for i, (key, name, unit, low, high, score) in enumerate(PARAMETERS, 1)]
        self.samples = [self._build_sample(1, 1020, "Tanque de almacenamiento"),
                        self._build_sample(2, 1020, "Grifo de la escuela")]
        self.results = []

    def send(self, method, url, headers, body=None):
        if self.offline:
            raise ConnectionFailed()
        path = urlsplit(url).path
        payload = json.loads(body) if body else {}
        self.calls.append((method, path, payload))
        self.urls.append((method, url))
        if (method, path) in self.fail_next:
            status, data = self.fail_next.pop((method, path))
            # Sin datos: respuesta con cuerpo vacío, como la de un intermediario anómalo
            return status, b"" if data is None else json.dumps(data).encode()
        status, data = self._route(method, path, payload, headers)
        if (method, path) in self.slow_next:
            self.slow_next.remove((method, path))
            raise ResponseTimeout()
        if data is None:
            return status, b""
        if isinstance(data, bytes):
            return status, data
        return status, json.dumps({"data": data} if status < 400 else data).encode()

    def _route(self, method, path, payload, headers):
        if path == "/estado":
            return 204, None
        path = path[len("/api"):]
        if (method, path) == ("POST", "/sesion"):
            return self._log_in(payload)
        user = self.tokens.get(headers.get("Authorization", "")[len("Bearer "):])
        if user is None:
            return _fail(401, "Su sesión no es válida.")
        if (method, path) == ("DELETE", "/sesion"):
            self.tokens.pop(headers["Authorization"][len("Bearer "):])
            return 204, None
        if path == "/perfil":
            return 200, user
        if (method, path) == ("POST", "/muestras") and "X-Clave-Envio" in headers:
            return self._submit_sample(payload, user, headers["X-Clave-Envio"])
        for pattern, handler in (
            (r"/muestras(?:/(\d+))?", self._samples),
            (r"/resultados(?:/([\w-]+))?", self._results),
            (r"/clientes/documento/(.+)", self._client_by_document),
            (r"/departamentos(?:/(\d+)/municipios)?", self._places),
            (r"/(clientes|encargados|parametros|usuarios)(?:/(\d+))?(/estado)?", self._records),
        ):
            match = re.fullmatch(pattern, path)
            if match:
                return handler(method, payload, user, *match.groups())
        return _fail(404, "No encontrado.")

    def _log_in(self, payload):
        user = next((u for u in self.users if u["email"] == payload.get("email")), None)
        if user is None or payload.get("password") != PASSWORD:
            return _fail(401, "Correo o contraseña incorrectos.")
        if user["estado"]:
            return _fail(403, "Su usuario está deshabilitado.")
        token = f"token-{len(self.tokens) + 1}-{user['id']}"
        self.tokens[token] = user
        return 201, {"token": token, "vence": "2027-01-01T00:00:00-05:00", "usuario": user}

    def _build_sample(self, sample_id, document, point):
        return {"id_muestra": sample_id, "documento": document, "punto_muestreo": point,
                "fecha_muestreo": "2026-12-30", "hora_muestreo": "08:10:00", "fecha_rrecepcion": "2026-12-30",
                "hora_rrecepcion": "09:00:00", "direccion": "Calle 4 # 2-10", "tipo_muestra": "Simple",
                "latitud": "4.861", "longitud": "-74.058", "altitud": "2560", "id_departamento": 1,
                "id_municipio": 1, "DepNombre": "Cundinamarca", "CiuNombre": "Chía", "Observaciones": None}

    def _client_name(self, document):
        return next((c["NombreCompleto"] for c in self.clients if int(c["documento"]) == int(document)), None)

    def _present_sample(self, sample):
        return {**sample, "NombreCompleto": self._client_name(sample["documento"])}

    def _samples(self, method, payload, user, sample_id):
        if method == "GET" and sample_id is None:
            return 200, [self._present_sample(s) for s in reversed(self.samples)]
        if method in ("POST", "DELETE") and user["Tipo_usuario"] == 2:
            return _fail(403, "No tiene permiso para esta acción.")
        if method == "POST":
            sample = {"id_muestra": max(s["id_muestra"] for s in self.samples) + 1}
            self.samples.append(sample)
        else:
            sample = next((s for s in self.samples if s["id_muestra"] == int(sample_id)), None)
            if sample is None:
                return _fail(404, "El registro no existe.")
        if method in ("POST", "PUT"):
            if self._client_name(payload["documento"]) is None:
                self.clients.append({"idCliente": len(self.clients) + 1, "documento": int(payload["documento"]),
                                     "NombreCompleto": payload["NombreCompleto"]})
            sample.update({k: v for k, v in payload.items() if k != "NombreCompleto"})
            sample.update(DepNombre="Cundinamarca", CiuNombre="Chía")
        if method == "DELETE":
            if any(r["id_muestra"] == sample["id_muestra"] for r in self.results):
                return _fail(409, "La muestra tiene resultados registrados y no se puede eliminar.")
            self.samples.remove(sample)
            return 204, None
        return (201 if method == "POST" else 200), self._present_sample(sample)

    def evaluate(self, values):
        """IRCA fijo del doble: basta para probar que la app muestra lo que diga el servidor."""
        states, analyzed, failed, invalid = {}, 0, 0, False
        for p in self.parameters:
            text = str(values.get(p["nom_bd"]) or "").replace(",", ".")
            if not text:
                continue
            try:
                number = float(text)
                if number < 0:
                    raise ValueError
            except ValueError:
                invalid = True
                message = "Escriba un número mayor o igual a 0" if text.startswith("-") else "Escriba un número"
                states[p["nom_bd"]] = {"estado": "invalido", "mensaje": message}
                continue
            met = float(p["minimo"]) <= number <= float(p["maximo"])
            states[p["nom_bd"]] = {"estado": "cumple" if met else "no_cumple", "mensaje": None}
            analyzed += p["puntaje_irca"] or 0
            failed += 0 if met else (p["puntaje_irca"] or 0)
        if invalid or not analyzed:
            return {"irca": None, "nivel_riesgo": None, "resultado": None, "alertas": [], "parametros": states}
        irca = round(failed / analyzed * 100, 1)
        level = next((name for top, name in ((5, "sin riesgo"), (14, "bajo"), (35, "medio"), (80, "alto"),
                                             (100, "inviable sanitariamente")) if irca <= top))
        return {"irca": irca, "nivel_riesgo": level, "resultado": "APTO" if irca <= 5 else "NO APTO",
                "alertas": [], "parametros": states}

    def _results(self, method, payload, user, key):
        if key == "parametros":
            return 200, self.parameters
        if key == "excel":
            return 200, self.excel
        if key == "vista-previa":
            return (200, self.evaluate(payload)) if self.with_preview else _fail(405, "Método no permitido.")
        if method == "GET" and key is None:
            return 200, [self._present_result(r) for r in reversed(self.results)]
        if method == "POST":
            result = {"id_resultado": len(self.results) + 1, "id_muestra": int(payload["id_muestra"])}
        else:
            result = next((r for r in self.results if r["id_resultado"] == int(key)), None)
            if result is None:
                return _fail(404, "El registro no existe.")
        if method == "DELETE":
            self.results.remove(result)
            return 204, None
        if method in ("POST", "PUT"):
            merged = {**result, **{k: v for k, v in payload.items() if k != "id_muestra"}}
            evaluation = self.evaluate(merged)
            if evaluation["irca"] is None:
                return _fail(422, "Registre al menos un parámetro que puntúe en el IRCA.")
            result.update(merged, irca=evaluation["irca"], nivel_riesgo=evaluation["nivel_riesgo"],
                          resultado=evaluation["resultado"])
            if method == "POST":
                self.results.append(result)
        return (201 if method == "POST" else 200), {**self._present_result(result), "alertas": []}

    def _present_result(self, result):
        sample = next(s for s in self.samples if s["id_muestra"] == result["id_muestra"])
        return {**result, "documento": sample["documento"], "punto_muestreo": sample["punto_muestreo"],
                "NombreCompleto": self._client_name(sample["documento"])}

    def _client_by_document(self, method, payload, user, document):
        name = self._client_name(unquote(document))
        if name is None:
            return _fail(404, "El registro no existe.")
        return 200, {"documento": int(document), "NombreCompleto": name}

    def _places(self, method, payload, user, department):
        if department is None:
            return 200, [{"id_departamento": 1, "DepNombre": "Cundinamarca"},
                         {"id_departamento": 2, "DepNombre": "Antioquia"}]
        offset = (int(department) - 1) * 100
        return 200, [{"id_municipio": offset + i, "CiuNombre": name, "id_departamento": int(department)}
                     for i, name in enumerate(MUNICIPALITIES[int(department)], 1)]

    def count(self, method, path):
        return sum(call[:2] == (method, path) for call in self.calls)

    def _submit_sample(self, payload, user, key):
        """Clave de envío, como en docs/api.md."""
        if (user["id"], key) not in self.submissions:
            status, sample = self._samples("POST", payload, user, None)
            if status == 201:
                self.submissions[user["id"], key] = sample["id_muestra"], dict(payload)
            return status, sample
        sample_id, sent = self.submissions[user["id"], key]
        sample = next((s for s in self.samples if s["id_muestra"] == sample_id), None)
        if sample is None:
            return _fail(409, "La muestra de ese envío ya se eliminó.")
        if sent != payload:
            return _fail(409, "Esta clave de envío ya se usó con otros datos.")
        return 200, self._present_sample(sample)

    def _records(self, method, payload, user, module, record_id, status):
        if user["Tipo_usuario"] == 2:
            return _fail(403, "No tiene permiso para esta acción.")
        store, key = {"clientes": (self.clients, "idCliente"), "encargados": (self.supervisors, "id_encargado"),
                      "parametros": (self.parameters, "id_parametro"), "usuarios": (self.users, "id")}[module]
        if method == "GET" and record_id is None:
            return 200, list(reversed(store))
        if method == "POST":
            record = {key: max([r[key] for r in store] or [0]) + 1, "estado": 0}
            store.append(record)
        else:
            record = next((r for r in store if r[key] == int(record_id)), None)
            if record is None:
                return _fail(404, "El registro no existe.")
        if method == "DELETE":
            store.remove(record)
            return 204, None
        record.update({k: v for k, v in payload.items() if k != "password"})
        return (201 if method == "POST" else 200), record


def _fail(status, message, fields=None):
    body = {"estado": status, "mensaje": message, "idError": "abc123"}
    if fields:
        body["errores"] = fields
    return status, body


class MemoryStore:
    """Reemplaza a JsonFile."""

    def __init__(self, data=None):
        self.data = dict(data or {})

    def read(self):
        return dict(self.data)

    def write(self, data):
        self.data = dict(data)

    def remove(self):
        self.data = {}


class ImmediateTasks:
    """Ejecuta las tareas al instante, sin hilos."""

    def run(self, work, done, key=None):
        from h2olab.ui.tasks import TaskRunner
        return TaskRunner(lambda callback: callback(), lambda job: job()).run(work, done, key)


class FixedLocator:
    """GPS de prueba: entrega una lectura fija o un motivo de fallo."""

    def __init__(self, reading=(4.861234, -74.058765, 2560.4), failure=None):
        self.reading, self.failure = reading, failure

    def locate(self, on_fix, on_fail):
        if self.failure:
            on_fail(self.failure)
        else:
            on_fix(*self.reading)

    def cancel(self):
        """No hay GPS que apagar."""
