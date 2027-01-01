"""La app se cierra a mitad del envío, contra un servidor real.

    python -m tests.offline_real URL [--shots carpeta]

El servidor necesita admin@prueba.test con la clave de tests/fakes.py y el cliente 1020.
Un primer proceso guarda una muestra y muere justo después de que el servidor la crea; un segundo proceso abre la
app con la misma carpeta de datos y debe enviarla sin duplicarla.
"""

import argparse
import os
import subprocess
import sys
import tempfile
import time

from tests.driver import Driver, run_scenario  # configura Kivy antes que todo lo demás

from h2olab.core import samples
from h2olab.core.http import UrllibTransport
from h2olab.ui.app import build_context
from tests.fakes import FixedLocator
from tests.walkthrough import log_in

POINT_VARIABLE = "H2OLAB_REAL_POINT"
KILLED = 7


class DiesAfterCreating(UrllibTransport):
    """El proceso muere sin atender la respuesta del alta."""

    armed = False

    def send(self, method, url, headers, body=None):
        answer = super().send(method, url, headers, body)
        if self.armed and method == "POST" and url.endswith("/muestras"):
            print(f"servidor respondió {answer[0]}; la app muere", flush=True)
            os._exit(KILLED)
        return answer


def count_on_server(d, point):
    return sum(sample["punto_muestreo"] == point for sample in d.ctx.api.list_samples())


def capture_and_die(d):
    yield 0.5
    yield from log_in(d, "admin@prueba.test")
    department = d.ctx.api.list_departments()[0]["id_departamento"]
    municipality = d.ctx.api.list_municipalities(department)[0]["id_municipio"]
    draft = samples.SampleDraft.create_new((department, municipality))
    for name, value in (("documento", "1020"), ("punto_muestreo", os.environ[POINT_VARIABLE]),
                        ("direccion", "PRUEBA Calle"), ("latitud", "4.8"), ("longitud", "-74"), ("altitud", "2600")):
        draft.set_value(name, value)
    draft.set_client("1020", "PRUEBA Acueducto El Roble")
    draft.step = samples.STEP_CONFIRM
    d.ctx.sample_draft = draft
    yield from d.tap("new-sample", 0.8)
    d.ctx.api._transport.armed = True
    yield from d.tap("save-sample", 5)


def reopen(d):
    point = os.environ[POINT_VARIABLE]
    for _ in range(40):
        yield 0.5
        if not d.ctx.queue.list_items():
            break
    assert not d.ctx.queue.list_items(), "al abrir no se envió lo guardado"
    assert count_on_server(d, point) == 1, f"hay {count_on_server(d, point)} muestras {point}"
    yield from d.tap("tab-queue", 0.8)
    d.expect("Todo está enviado.")
    yield from d.shot("h6_real_reabierta")
    print("una sola muestra en el servidor", flush=True)


def run_step(step, url, data_dir, shots):
    ctx = build_context(data_dir, transport=DiesAfterCreating(), locator=FixedLocator())
    ctx.settings.save_server_url(url)
    error = run_scenario(Driver(ctx, shots, "light_"), capture_and_die if step == "capture" else reopen)
    if error:
        print(error)
    return 1 if error else 0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("url")
    parser.add_argument("--shots")
    parser.add_argument("--step", choices=("capture", "reopen"))
    parser.add_argument("--data")
    options = parser.parse_args()
    if options.step:
        return run_step(options.step, options.url, options.data, options.shots)

    environment = {**os.environ, POINT_VARIABLE: f"PRUEBA Cierre {int(time.time()) % 100000}",
                   "PYTHONIOENCODING": "utf-8"}
    with tempfile.TemporaryDirectory() as data_dir:
        for step, expected in (("capture", KILLED), ("reopen", 0)):
            command = [sys.executable, "-B", "-m", "tests.offline_real", options.url, "--step", step, "--data", data_dir]
            if options.shots:
                command += ["--shots", options.shots]
            code = subprocess.run(command, env=environment, timeout=120).returncode
            saved = os.listdir(os.path.join(data_dir, "pending"))
            print(f"{step}: salida {code}, guardadas {len(saved)}", flush=True)
            if code != expected:
                return 1
    print("CIERRE A MITAD DEL ENVÍO: CORRECTO")
    return 0


if __name__ == "__main__":
    sys.exit(main())
