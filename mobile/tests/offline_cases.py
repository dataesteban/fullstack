"""Captura sin conexión, con toques en la ventana real.

    python -m tests.offline_cases [--shots carpeta]
"""

import argparse
import os
import sys
import tempfile

from tests.driver import Driver, run_scenario  # configura Kivy antes que todo lo demás

from kivymd.app import MDApp

from h2olab.ui.app import build_context
from tests.fakes import FakeServer, FixedLocator
from tests.regressions import HeldTasks, fill_new_sample, server_of
from tests.walkthrough import log_in, log_out

POST = ("POST", "/api/muestras")


def points(d):
    return [sample.get("punto_muestreo") for sample in server_of(d).samples]


def waiting(d):
    return d.ctx.queue.list_items()


def capture(d, point):
    """Guarda una muestra desde el último paso."""
    yield from fill_new_sample(d, point)
    yield from d.tap("save-sample", 0.8)


def capture_by_hand(d):
    """Sin señal y de principio a fin: el inicio deja registrar y las listas están guardadas."""
    yield from d.tap("tab-home", 0.8)
    yield from d.tap("new-sample", 0.8)
    yield from d.type("documento", "555000")
    yield from d.type("punto_muestreo", "PRUEBA Rio sin senal")
    yield from d.tap("next", 0.8)
    d.expect("Sin conexión: escriba el nombre del cliente")
    yield from d.type("NombreCompleto", "PRUEBA Vereda")
    yield from d.tap("next", 0.8)
    yield from d.tap("id_departamento", 0.6)
    yield from d.tap("Antioquia", 0.6)
    yield from d.tap("id_municipio", 0.6)
    yield from d.tap("Envigado", 0.6)
    yield from d.type("direccion", "PRUEBA Finca 1")
    yield from d.tap("next", 0.8)
    yield from d.tap("save-sample", 0.8)


def check_capture_and_send(d):
    """Queda en Por enviar y, al volver la señal, sale una sola vez y en orden."""
    server = server_of(d)
    yield 11
    assert d.ctx.places.list_municipalities(2), "no se guardaron las listas de lugares"
    server.offline = True
    yield from d.tap("tab-samples", 0.8)
    d.expect("Sin conexión. Las muestras nuevas se guardan en el teléfono.")
    yield from capture_by_hand(d)
    d.expect("Guardada en el teléfono. Se enviará al volver la conexión.")
    d.expect("PRUEBA Vereda")
    yield from capture(d, "PRUEBA Segunda")
    assert len(waiting(d)) == 2 and d.find("queue-count").children[0].text == "2"
    assert d.ctx.sample_draft is None
    yield from d.shot("h6_por_enviar")

    yield from d.tap("send-queue", 0.8)
    d.expect("Todavía no hay conexión. Las muestras siguen guardadas.")

    yield from d.tap("tab-more", 0.6)
    yield from d.tap("log-out", 0.6)
    d.expect("Hay 2 muestras por enviar")
    yield from d.shot("h6_cerrar_sesion")
    yield from d.tap("Cancelar", 0.6)
    assert d.ctx.session.is_open

    server.offline = False
    before = server.count(*POST)
    yield from d.tap("tab-queue", 0.6)
    yield from d.tap("send-queue", 0.8)
    d.expect("Muestras enviadas: 2")
    d.expect("Todo está enviado.")
    assert server.count(*POST) == before + 2
    assert points(d)[-2:] == ["PRUEBA Rio sin senal", "PRUEBA Segunda"]
    assert not d.exists("queue-count")


def check_automatic_retry(d):
    """Sin tocar nada: el reintento programado, volver a la app y reabrirla envían lo guardado."""
    server, app = server_of(d), MDApp.get_running_app()
    scheduled = []

    def record(callback, delay):
        scheduled.append((callback, delay))
        return type("Event", (), {"cancel": lambda self: None})()

    original, d.ctx.queue._schedule = d.ctx.queue._schedule, record
    triggers = (("reintento", lambda: scheduled[-1][0](0)), ("volver", app.on_resume),
                ("reabrir", app.open_first_screen))
    for name, trigger in triggers:
        server.offline = True
        yield from capture(d, f"PRUEBA {name}")
        assert len(waiting(d)) == 1 and 0 < scheduled[-1][1] <= 30
        server.offline = False
        trigger()
        yield 0.8
        assert not waiting(d) and points(d).count(f"PRUEBA {name}") == 1, name
    d.ctx.queue._schedule = original


def check_server_busy(d):
    """429 y 5xx: se conserva y se reintenta, sin adelantar las siguientes."""
    server = server_of(d)
    for status, message in ((429, "Demasiados intentos."), (500, "SQLSTATE[x]")):
        server.fail_next[POST] = (status, {"mensaje": message, "idError": "a1"})
        yield from capture(d, f"PRUEBA {status}")
        d.expect("El servidor no pudo recibirla; se reintentará.")
        d.expect_absent("SQLSTATE")
        assert waiting(d)[0]["state"] == "pending"
        yield from d.tap("send-queue", 0.8)
        d.expect("Todo está enviado.")
        assert points(d).count(f"PRUEBA {status}") == 1


def check_rejected_and_corrected(d):
    """422: se ve el motivo, se corrige y sale; las demás no se detienen."""
    server = server_of(d)
    server.offline = True
    yield from capture(d, "PRUEBA Rechazada")
    yield from capture(d, "PRUEBA Detras")
    server.offline = False
    server.fail_next[POST] = (422, {"mensaje": "Revise los datos enviados.",
                                    "errores": {"direccion": "La dirección ya no es válida."}})
    yield from d.tap("send-queue", 0.8)
    d.expect("Rechazada: La dirección ya no es válida.")
    d.expect("Muestras por corregir: 1.")
    assert points(d).count("PRUEBA Detras") == 1 and len(waiting(d)) == 1
    yield from d.shot("h6_rechazada")
    yield from d.tap("fix-0", 0.8)
    d.expect("Corregir muestra")
    d.expect("La dirección ya no es válida.")
    yield from d.type("direccion", "PRUEBA Corregida")
    yield from d.tap("next", 0.8)
    yield from d.tap("save-sample", 0.8)
    d.expect("Registrar resultado")
    assert not waiting(d) and points(d).count("PRUEBA Rechazada") == 1


def check_forbidden_and_discard(d):
    """403: rechazada con el motivo; descartar pide confirmación."""
    server = server_of(d)
    server.offline = True
    yield from capture(d, "PRUEBA Sin permiso")
    server.offline = False
    server.fail_next[POST] = (403, {"mensaje": "No tiene permiso para esta acción."})
    yield from d.tap("send-queue", 0.8)
    d.expect("Rechazada: No tiene permiso para esta acción.")
    assert d.exists("retry-0")
    yield from d.tap("discard-0", 0.6)
    yield from d.tap("Cancelar", 0.6)
    assert len(waiting(d)) == 1
    yield from d.tap("discard-0", 0.6)
    yield from d.tap("confirm", 0.8)
    assert not waiting(d) and "PRUEBA Sin permiso" not in points(d)


def check_other_user_and_expired_session(d):
    """Cada quien ve y envía lo suyo; con la sesión vencida no se pierde nada."""
    server = server_of(d)
    server.offline = True
    yield from capture(d, "PRUEBA De Ana")
    server.offline = False
    server.tokens.clear()
    yield from d.tap("send-queue", 0.8)
    d.expect("Su sesión terminó. Ingrese de nuevo.")
    before = server.count(*POST)

    yield from log_in(d, "segundo@prueba.test")
    yield from d.tap("tab-queue", 0.6)
    d.expect("Todo está enviado.")
    assert server.count(*POST) == before and "PRUEBA De Ana" not in points(d)
    yield from log_out(d)

    yield from log_in(d, "admin@prueba.test")
    yield 0.8
    assert points(d).count("PRUEBA De Ana") == 1 and not waiting(d)


def check_damaged_file(d):
    """Un archivo dañado se aparta y avisa; las demás muestras salen."""
    server = server_of(d)
    server.offline = True
    yield from capture(d, "PRUEBA Sana")
    folder = os.path.join(os.path.dirname(os.environ["H2OLAB_EXPORT_DIR"]), "data", "pending")
    with open(os.path.join(folder, "roto.json"), "w", encoding="utf-8") as handle:
        handle.write('{"key": "ro')
    server.offline = False
    yield from d.tap("send-queue", 0.8)
    d.expect("Muestras guardadas que no se pudieron leer: 1.")
    assert points(d).count("PRUEBA Sana") == 1
    yield from d.shot("h6_danado")


def check_form_while_sending(d):
    """Mientras se envía: el formulario reabierto sigue ocupado y la lista no deja descartar."""
    server, tasks = server_of(d), d.ctx.tasks
    yield from fill_new_sample(d, "PRUEBA Lenta")
    tasks.hold = True
    yield from d.tap("save-sample")
    tasks.hold = False
    assert len(waiting(d)) == 1, "no quedó en el teléfono antes de enviar"
    d.ctx.nav.reset("queue")
    yield 0.5
    d.expect("Enviando")
    assert not d.exists("discard-0")
    tasks.release()
    yield 0.8
    d.expect("Todo está enviado.")
    assert points(d).count("PRUEBA Lenta") == 1 and server.count(*POST)


def check_edit_needs_connection(d):
    """Editar, eliminar y resultados necesitan conexión y lo dicen."""
    yield from d.tap("tab-samples", 0.8)
    yield from d.tap("sample-2", 0.8)
    server_of(d).offline = True
    yield from d.tap("delete-sample", 0.6)
    yield from d.tap("confirm", 0.8)
    d.expect("para editar, eliminar, exportar o registrar resultados se necesita conexión")
    server_of(d).offline = False


def folder_files():
    folder = os.path.join(os.path.dirname(os.environ["H2OLAB_EXPORT_DIR"]), "data", "pending")
    return [name for name in os.listdir(folder) if name.endswith(".json")]


def clear_queue(d):
    """Cada caso empieza sin pendientes aunque el anterior haya fallado."""
    server_of(d).offline = False
    d.ctx.queue.reset()
    for item in d.ctx.queue.list_items():
        d.ctx.queue.discard(item["key"])
    d.ctx.sample_draft = None
    d.ctx.nav.reset("home")
    yield 0.4


def capture_offline(d, point):
    server_of(d).offline = True
    yield from capture(d, point)
    server_of(d).offline = False


def check_role_lost_on_send(d):
    """B1: el rol se pierde justo al guardar; la muestra queda rechazada y visible."""
    server = server_of(d)
    yield from log_out(d)
    yield from log_in(d, "segundo@prueba.test")
    user = next(u for u in server.users if u["email"] == "segundo@prueba.test")
    yield from fill_new_sample(d, "PRUEBA Degradado")
    user["Tipo_usuario"] = 2
    server.fail_next[POST] = (403, {"mensaje": "No tiene permiso para esta acción."})
    yield from d.tap("save-sample", 1.2)
    assert len(folder_files()) == 1, "el 403 borró la muestra"
    assert d.ctx.user["Tipo_usuario"] == 2
    yield from d.tap("tab-queue", 0.8)
    d.expect("Rechazada: No tiene permiso para esta acción.")
    user["Tipo_usuario"] = 1
    d.ctx.refresh_profile()
    yield 1
    yield from d.tap("retry-0", 1.2)
    assert not folder_files() and points(d).count("PRUEBA Degradado") == 1
    yield from log_out(d)
    yield from log_in(d, "admin@prueba.test")


def check_rejected_in_form_survives(d):
    """m1: un 422 recibido en el formulario no borra el archivo."""
    server = server_of(d)
    yield from fill_new_sample(d, "PRUEBA En formulario")
    server.fail_next[POST] = (422, {"mensaje": "Revise los datos enviados.",
                                    "errores": {"direccion": "La dirección ya no es válida."}})
    yield from d.tap("save-sample", 1.2)
    d.expect("La dirección ya no es válida.")
    assert len(folder_files()) == 1, "el 422 borró la muestra"
    # Como si la app se cerrara: lo que queda es lo guardado
    d.ctx.nav.reset("queue")
    yield 0.8
    yield from d.tap("fix-0", 0.8)
    yield from d.type("direccion", "PRUEBA Corregida")
    yield from d.tap("next", 0.8)
    yield from d.tap("save-sample", 1.2)
    assert not folder_files() and points(d).count("PRUEBA En formulario") == 1


def check_location_correction(d):
    """m2: una coordenada rechazada se corrige en su campo, con el motivo a la vista."""
    server = server_of(d)
    yield from capture_offline(d, "PRUEBA Coordenada")
    server.fail_next[POST] = (422, {"mensaje": "Revise los datos enviados.",
                                    "errores": {"latitud": "La latitud debe ser un número."}})
    d.ctx.queue.flush(manual=True)
    yield 0.8
    d.ctx.nav.reset("queue")
    yield 0.8
    yield from d.tap("fix-0", 1.0)
    assert d.exists("latitud"), "no se abrió el campo de latitud"
    d.expect("La latitud debe ser un número.")


def check_discard_while_sending(d):
    """m3: confirmar el descarte cuando ya se está enviando no descarta, y se explica."""
    yield from capture_offline(d, "PRUEBA Descarte")
    d.ctx.nav.reset("queue")
    yield 0.8
    yield from d.tap("discard-0", 0.6)
    d.ctx.tasks.hold = True
    d.ctx.queue.flush()
    d.ctx.tasks.hold = False
    yield from d.tap("confirm", 0.6)
    d.expect("no se puede descartar")
    assert len(folder_files()) == 1, "borró lo que se estaba enviando"
    d.ctx.tasks.release()
    yield 0.8
    assert not folder_files() and points(d).count("PRUEBA Descarte") == 1


def check_unconfirmed_answer(d):
    """m5: un 200 sin id_muestra no confirma nada."""
    server = server_of(d)
    yield from capture_offline(d, "PRUEBA Vacia")
    server.fail_next[POST] = (200, None)
    d.ctx.queue.flush(manual=True)
    yield 0.8
    assert len(folder_files()) == 1, "se borró sin confirmación"
    d.ctx.queue.flush(manual=True)
    yield 0.8
    assert not folder_files() and points(d).count("PRUEBA Vacia") == 1


def check_removal_fails(d):
    """m8: si el archivo no se puede borrar, la app sigue y el reenvío no duplica."""
    store = d.ctx.queue._store

    def deny(_key):
        del store.remove
        raise PermissionError("PRUEBA archivo en uso")

    yield from fill_new_sample(d, "PRUEBA Sin borrar")
    store.remove = deny
    yield from d.tap("save-sample", 1.2)
    assert len(folder_files()) == 1
    d.ctx.queue.flush(manual=True)
    yield 0.8
    assert not folder_files() and points(d).count("PRUEBA Sin borrar") == 1


def check_permanent_failure(d):
    """m4: un 500 permanente deja pasar a las demás a la tercera vez y no dice 'sin conexión'."""
    server = server_of(d)
    original = server.send

    def send(method, url, headers, body=None):
        if not server.offline and method == "POST" and body and b"PRUEBA Toxica" in body:
            return 500, b'{"mensaje": "SQLSTATE[x]"}'
        return original(method, url, headers, body)

    server.send = send
    server.offline = True
    yield from capture(d, "PRUEBA Toxica")
    yield from capture(d, "PRUEBA Sigue")
    server.offline = False
    for _ in range(2):
        d.ctx.queue.flush(manual=True)
        yield 0.8
        assert len(folder_files()) == 2, "no se respetó el orden antes del tercer fallo"
    d.ctx.nav.reset("queue")
    yield from d.tap("send-queue", 1.2)
    assert len(folder_files()) == 1 and points(d).count("PRUEBA Sigue") == 1
    d.expect("El servidor no ha podido recibirla. Se reintentará más tarde.")
    d.expect_absent("Sin conexión")
    yield from d.shot("h6_r2_pospuesta")
    server.send = original
    yield from d.tap("send-queue", 1.2)
    assert not folder_files() and points(d).count("PRUEBA Toxica") == 1


def check_other_accounts(d):
    """m6: de otra cuenta solo se sabe cuántas hay; un administrador puede descartarlas."""
    yield from log_out(d)
    yield from log_in(d, "segundo@prueba.test")
    yield from capture_offline(d, "PRUEBA Ajena")
    d.ctx.log_out()
    yield 0.6
    yield from log_in(d, "admin@prueba.test")
    d.expect("Hay 1 muestra de otra cuenta en este teléfono.")
    yield from d.tap("tab-queue", 0.8)
    d.expect("Hay 1 muestra de otra cuenta en este teléfono.")
    d.expect_absent("PRUEBA Ajena")
    yield from d.shot("h6_r2_otra_cuenta")
    yield from d.tap("discard-others", 0.6)
    yield from d.tap("Cancelar", 0.6)
    assert len(folder_files()) == 1
    yield from d.tap("discard-others", 0.6)
    yield from d.tap("confirm", 0.8)
    assert not folder_files()
    d.expect_absent("de otra cuenta")


def check_save_as_new_keeps_one_file(d):
    """Guardar como nueva cambia la clave en el mismo archivo: nunca hay dos copias, aunque no se pueda borrar."""
    server, store = server_of(d), d.ctx.queue._store

    def deny(_key):
        raise PermissionError("PRUEBA corte antes de borrar")

    # Desde la lista
    yield from capture_offline(d, "PRUEBA Nueva lista")
    server.fail_next[POST] = (409, {"mensaje": "La muestra de este envío ya se eliminó."})
    d.ctx.queue.flush(manual=True)
    yield 0.8
    d.ctx.nav.reset("queue")
    yield 0.8
    old = waiting(d)[0]["key"]
    store.remove = deny
    d.ctx.tasks.hold = True
    yield from d.tap("as-new-0", 0.6)
    d.ctx.tasks.hold = False
    assert len(folder_files()) == 1, f"quedaron copias: {folder_files()}"
    assert waiting(d)[0]["key"] != old
    del store.remove
    d.ctx.tasks.release()
    yield 0.8
    assert not folder_files() and points(d).count("PRUEBA Nueva lista") == 1

    # Desde el formulario
    yield from fill_new_sample(d, "PRUEBA Nueva formulario")
    server.fail_next[POST] = (409, {"mensaje": "La muestra de este envío ya se eliminó."})
    yield from d.tap("save-sample", 1.2)
    store.remove = deny
    d.ctx.tasks.hold = True
    yield from d.tap("Guardar como muestra nueva", 0.8)
    d.ctx.tasks.hold = False
    assert len(folder_files()) == 1, f"quedaron copias: {folder_files()}"
    del store.remove
    d.ctx.tasks.release()
    yield 0.8
    assert not folder_files() and points(d).count("PRUEBA Nueva formulario") == 1


def check_only_root_discards_others(d):
    """El Admin. secundario ve cuántas hay y a quién acudir, pero no puede descartarlas."""
    yield from capture_offline(d, "PRUEBA Del principal")
    d.ctx.log_out()
    yield 0.6
    yield from log_in(d, "segundo@prueba.test")
    d.expect("Pida a un Administrador que las revise.")
    yield from d.tap("tab-queue", 0.8)
    d.expect("Hay 1 muestra de otra cuenta en este teléfono.")
    d.expect("Pida a un Administrador que las revise.")
    assert not d.exists("discard-others"), "el Admin. secundario puede descartarlas"
    d.ctx.log_out()
    yield 0.6
    yield from log_in(d, "admin@prueba.test")
    yield 0.8
    assert points(d).count("PRUEBA Del principal") == 1


ROUND_TWO = (check_role_lost_on_send, check_rejected_in_form_survives, check_location_correction,
             check_discard_while_sending, check_unconfirmed_answer, check_removal_fails, check_permanent_failure,
             check_other_accounts, check_save_as_new_keeps_one_file, check_only_root_discards_others)


def only(d, name):
    """Un caso de la ronda 2 solo, para verlo fallar sin su arreglo."""
    yield 0.5
    yield from log_in(d, "admin@prueba.test")
    yield from globals()[name](d)


def scenario(d):
    yield 0.5
    yield from log_in(d, "admin@prueba.test")
    for part in (check_capture_and_send, check_automatic_retry, check_server_busy, check_rejected_and_corrected,
                 check_forbidden_and_discard, check_other_user_and_expired_session, check_damaged_file,
                 check_form_while_sending, check_edit_needs_connection):
        yield from part(d)
        print(f"ok {part.__name__}", flush=True)
    for part in ROUND_TWO:
        yield from clear_queue(d)
        yield from part(d)
        print(f"ok {part.__name__}", flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--shots")
    parser.add_argument("--only")
    options = parser.parse_args()

    with tempfile.TemporaryDirectory() as folder:
        data_dir = os.path.join(folder, "data")
        os.environ["H2OLAB_EXPORT_DIR"] = os.path.join(folder, "export")
        os.makedirs(os.environ["H2OLAB_EXPORT_DIR"])
        ctx = build_context(data_dir, transport=FakeServer(), tasks=HeldTasks(), locator=FixedLocator())
        error = run_scenario(Driver(ctx, options.shots, "light_"),
                             (lambda d: only(d, options.only)) if options.only else scenario)
    if error:
        print(error)
        return 1
    print("CASOS COMPLETOS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
