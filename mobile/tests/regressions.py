"""Casos de la revisión, con toques en la ventana real y un servidor que responde cuando se le indica.

    python -m tests.regressions [--shots carpeta]
"""

import argparse
import os
import sys
import tempfile

from tests.driver import Driver, run_scenario  # configura Kivy antes que todo lo demás

from kivymd.app import MDApp

from h2olab.core import samples
from h2olab.ui.app import build_context
from h2olab.ui.tasks import TaskRunner
from tests.fakes import FakeServer, FixedLocator
from tests.walkthrough import log_in, log_out


class HeldTasks(TaskRunner):
    """Con hold activo las peticiones quedan en espera hasta release(), como con un servidor lento."""

    def __init__(self):
        super().__init__(lambda callback: callback(), self._execute_or_hold)
        self.hold = False
        self.jobs = []

    def _execute_or_hold(self, job):
        if self.hold:
            self.jobs.append(job)
        else:
            job()

    def release(self):
        self.hold = False
        jobs, self.jobs = self.jobs, []
        for job in jobs:
            job()


def server_of(d):
    return d.ctx.api._transport


def fill_new_sample(d, point):
    """Deja un borrador completo en el último paso."""
    draft = samples.SampleDraft.create_new((1, 1))
    for name, value in (("documento", "1020"), ("punto_muestreo", point), ("direccion", "PRUEBA Calle"),
                        ("latitud", "4.8"), ("longitud", "-74"), ("altitud", "2600")):
        draft.set_value(name, value)
    draft.set_client("1020", "PRUEBA Acueducto El Roble")
    draft.step = samples.STEP_CONFIRM
    d.ctx.sample_draft = draft
    yield from d.tap("tab-home", 0.6)
    yield from d.tap("new-sample", 0.8)


def check_role_change(d):
    """B1: el rol nuevo llega al volver a primer plano, al reabrir y ante un 403."""
    account = server_of(d).users[1]
    app = MDApp.get_running_app()
    yield from log_in(d, "segundo@prueba.test")
    assert d.exists("new-sample")

    account["Tipo_usuario"] = 2
    app.on_resume()
    yield 0.6
    assert not d.exists("new-sample"), "al volver a la app sigue el rol anterior"
    d.expect("Su rol cambió a Administrativo.")

    account["Tipo_usuario"] = 1
    app.open_first_screen()
    yield 0.6
    assert d.exists("new-sample"), "al reabrir sigue el rol anterior"

    yield from d.tap("tab-more", 0.6)
    account["Tipo_usuario"] = 2
    server_of(d).fail_next[("GET", "/api/usuarios")] = (403, {"mensaje": "No tiene permiso para esta acción."})
    yield from d.tap("Usuarios", 0.8)
    assert not d.exists("new-record") and not d.exists("new-sample"), "el 403 no actualizó el menú"
    assert not d.ctx.session.user["Tipo_usuario"] == 1
    account["Tipo_usuario"] = 1
    yield from log_out(d)


def check_sample_in_flight(d):
    """B2: el formulario reabierto sigue en Guardando... y no se envía dos veces."""
    server, tasks = server_of(d), d.ctx.tasks
    before = len(server.samples)
    yield from fill_new_sample(d, "PRUEBA Envio lento")
    tasks.hold = True
    yield from d.tap("save-sample")
    tasks.hold = False
    for _ in range(3):
        yield from d.back()
    d.expect("Por analizar")
    yield from d.tap("new-sample", 0.8)
    d.expect("Guardando...")
    assert d.find("save-sample").disabled, "el formulario reabierto permite guardar otra vez"
    yield from d.tap("tipo_muestra", 0.6)
    assert not d.exists("Compuesta"), "se puede cambiar lo que se está guardando"
    yield from d.shot("r2_guardando")
    tasks.release()
    yield 0.8
    d.expect("Registrar resultado")
    d.expect("Los cambios se guardaron.")
    assert len(server.samples) == before + 1 and server.count("POST", "/api/muestras") == 1
    assert d.ctx.sample_draft is None


def open_new_record(d, title):
    yield from d.tap("tab-more", 0.6)
    yield from d.tap(title, 0.6)
    yield from d.tap("new-record", 0.6)


def check_two_records_in_flight(d):
    """B2: guardar un registro distinto sí se envía aunque otro siga en curso."""
    server, tasks = server_of(d), d.ctx.tasks
    yield from open_new_record(d, "Clientes")
    yield from d.type("documento", "7001")
    yield from d.type("NombreCompleto", "PRUEBA Cliente lento")
    tasks.hold = True
    yield from d.tap("save-record")
    tasks.hold = False
    d.ctx.nav.reset("home")
    yield from open_new_record(d, "Encargados de muestra")
    yield from d.type("Nombre_completo", "PRUEBA Encargado")
    yield from d.tap("Cargo", 0.6)
    yield from d.tap("Aprendiz", 0.6)
    yield from d.tap("Genero", 0.6)
    yield from d.tap("Masculino", 0.6)
    yield from d.type("Correo", "encargado@prueba.test")
    yield from d.type("Telefono", "3000000000")
    tasks.hold = True
    yield from d.tap("save-record")
    tasks.hold = False
    assert len(tasks.jobs) == 2, f"se esperaban dos envíos y hay {len(tasks.jobs)}"

    # Volver al cliente mientras se guarda: conserva lo escrito y sigue ocupado
    d.ctx.nav.reset("home")
    yield from open_new_record(d, "Clientes")
    assert d.find("NombreCompleto").text == "PRUEBA Cliente lento" and d.find("save-record").disabled
    assert d.find("NombreCompleto").readonly and d.find("Genero").locked, "los campos no quedaron bloqueados"
    tasks.release()
    yield 0.8
    assert server.count("POST", "/api/clientes") == 1 and server.count("POST", "/api/encargados") == 1
    assert d.exists("new-record"), "el formulario reabierto no se actualizó al terminar"


def check_success_space(d):
    """El aviso de éxito se cierra sin mover los botones que hay debajo."""
    notifier, area = d.ctx.notifier, d.ctx.shell.notice_area
    assert notifier.current, "no hay aviso de éxito en pantalla"
    position = d.find("edit-sample").to_window(0, 0)
    yield 7
    assert notifier.current is None, "el aviso de éxito no se cerró"
    assert d.find("edit-sample").to_window(0, 0) == position, "los botones se movieron al cerrarse el aviso"
    yield from d.drag_up()
    assert area.height == 0, "al desplazarse no se liberó el espacio"
    notifier.succeed("Listo.")
    notifier._close()
    yield 0.3
    assert area.height > 0
    yield from d.tap("tab-home", 0.6)
    assert area.height == 0, "al cambiar de pantalla no se liberó el espacio"


def check_result_in_flight(d):
    """El resultado reabierto mientras se guarda muestra lo enviado y no se puede cambiar."""
    server, tasks = server_of(d), d.ctx.tasks
    yield from d.tap("tab-samples", 0.6)
    yield from d.tap("sample-1", 0.6)
    yield from d.tap("new-result", 0.8)
    yield from d.type("cloro", "1")
    tasks.hold = True
    yield from d.tap("save-result")
    tasks.hold = False
    yield from d.back(0.6)
    yield from d.tap("new-result", 0.8)
    assert d.find("cloro").readonly and d.find("fecha_resultado").locked and d.find("save-result").disabled
    tasks.release()
    yield 0.8
    d.expect("Valores medidos")
    assert server.count("POST", "/api/resultados") == 1


def check_delete_in_flight(d):
    """B2: al volver a lo que se está eliminando, el botón lo dice."""
    server, tasks = server_of(d), d.ctx.tasks
    yield from d.tap("tab-samples", 0.6)
    yield from d.tap("sample-2", 0.6)
    yield from d.tap("delete-sample", 0.6)
    tasks.hold = True
    yield from d.tap("confirm", 0.6)
    d.expect("Eliminando...")
    tasks.hold = False
    yield from d.back(0.6)
    yield from d.tap("sample-2", 0.6)
    d.expect("Eliminando...")
    assert d.find("delete-sample").disabled
    tasks.release()
    yield 0.8
    assert server.count("DELETE", "/api/muestras/2") == 1
    assert not d.exists("sample-2") and not d.exists("delete-sample")


def check_fake_excel(d):
    """B3: una página de un portal cautivo no se guarda como Excel."""
    folder = os.environ["H2OLAB_EXPORT_DIR"]
    before = set(os.listdir(folder))
    server_of(d).excel = b"<html><body>Portal de la red</body></html>"
    yield from d.tap("tab-results", 0.6)
    yield from d.tap("export", 0.8)
    d.expect("El servidor no devolvió un archivo de Excel.")
    d.expect_absent("Excel guardado")
    assert set(os.listdir(folder)) == before, "se guardó un archivo falso"


def check_notice_space(d):
    """m1: el aviso de error no tapa la pantalla y se cierra al cambiarla."""
    notice = d.ctx.shell.notice_area
    search_field = d.ctx.shell.screen.page
    assert notice.height > 0 and notice.y >= search_field.top - 1, "el aviso tapa el contenido"
    yield from d.shot("r2_aviso")
    yield from d.tap("tab-home", 0.6)
    d.expect_absent("El servidor no devolvió")
    assert notice.height == 0


def check_timeout_and_retry(d):
    """m3: si el servidor tarda, reintentar no duplica."""
    server = server_of(d)
    before = len(server.samples)
    yield from fill_new_sample(d, "PRUEBA Tarda")
    server.slow_next.add(("POST", "/api/muestras"))
    yield from d.tap("save-sample", 0.8)
    d.expect("no se duplicará")
    d.expect_absent("Sin conexión")
    yield from d.tap("send-queue", 0.8)
    d.expect("Todo está enviado.")
    assert len(server.samples) == before + 1


def check_used_key(d):
    """La clave ya se usó y la muestra se eliminó: la persona decide."""
    server = server_of(d)
    before = len(server.samples)
    yield from fill_new_sample(d, "PRUEBA Primera")
    server.slow_next.add(("POST", "/api/muestras"))
    yield from d.tap("save-sample", 0.8)
    server.samples.pop()
    yield from d.tap("send-queue", 0.8)
    d.expect("La muestra de ese envío ya se eliminó.")
    yield from d.shot("r2_ya_enviado")
    yield from d.tap("as-new-0", 0.8)
    d.expect("Todo está enviado.")
    assert len(server.samples) == before + 1 and not d.ctx.queue.list_items()


def check_conflict_in_form(d):
    """Si el 409 llega al guardar desde el formulario, se explica sin jerga."""
    server = server_of(d)
    before = len(server.samples)
    yield from fill_new_sample(d, "PRUEBA Conflicto")
    server.fail_next[("POST", "/api/muestras")] = (409, {"mensaje": "Esta clave de envío ya se usó con otros datos."})
    yield from d.tap("save-sample", 0.8)
    d.expect("Este formulario ya se había enviado")
    d.expect("Esta muestra ya se había enviado con otros datos.")
    d.expect_absent("clave de envío")
    yield from d.tap("Guardar como muestra nueva", 0.8)
    d.expect("Registrar resultado")
    assert len(server.samples) == before + 1 and d.ctx.sample_draft is None and not d.ctx.queue.list_items()


def check_lookup_indicator(d):
    """m5: Siguiente muestra que está consultando el documento."""
    tasks = d.ctx.tasks
    yield from d.tap("tab-home", 0.6)
    yield from d.tap("new-sample", 0.8)
    tasks.hold = True
    yield from d.type("documento", "1020")
    yield from d.type("punto_muestreo", "PRUEBA Punto")
    yield from d.tap("next")
    d.expect("Consultando documento...")
    tasks.release()
    yield 0.8
    d.expect("Dirección")


def check_search_waits(d):
    """m7: la lista se filtra cuando se deja de escribir."""
    yield from d.back()
    yield from d.back()
    yield from d.tap("tab-samples", 0.6)
    yield from d.type("search", "no existe")
    d.expect_absent("No hay muestras que coincidan.")
    yield 0.8
    d.expect("No hay muestras que coincidan.")


def check_server_change(d):
    """m4: el token se revoca en el servidor anterior."""
    previous = d.ctx.settings.server_url
    yield from d.tap("tab-more", 0.6)
    yield from d.tap("Ajustes del servidor", 0.6)
    yield from d.type("server", "192.168.50.50")
    yield from d.tap("Guardar ajustes", 0.8)
    assert not d.ctx.session.is_open
    assert ("DELETE", previous + "/api/sesion") in server_of(d).urls


def scenario(d):
    yield 0.5
    yield from check_role_change(d)
    print("ok check_role_change", flush=True)
    yield from log_in(d, "admin@prueba.test")
    for part in (check_sample_in_flight, check_success_space, check_two_records_in_flight,
                 check_result_in_flight, check_delete_in_flight, check_fake_excel,
                 check_notice_space, check_timeout_and_retry, check_used_key,
                 check_conflict_in_form, check_lookup_indicator,
                 check_search_waits, check_server_change):
        yield from part(d)
        print(f"ok {part.__name__}", flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--shots")
    options = parser.parse_args()

    with tempfile.TemporaryDirectory() as data_dir:
        os.environ["H2OLAB_EXPORT_DIR"] = data_dir
        ctx = build_context(data_dir, transport=FakeServer(), tasks=HeldTasks(), locator=FixedLocator())
        error = run_scenario(Driver(ctx, options.shots, "light_"), scenario)
    if error:
        print(error)
        return 1
    print("CASOS COMPLETOS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
