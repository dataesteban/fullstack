"""Recorrido completo de la app, contra el doble de la API o contra un servidor real.

    python -m tests.walkthrough [--theme dark] [--shots carpeta] [--real URL]

Con --real los usuarios deben existir: admin, segundo y administrativo @prueba.test,
todos con la clave de tests/fakes.py.
"""

import argparse
import os
import sys
import tempfile
import time
from datetime import date

from tests.driver import Driver, run_scenario  # configura Kivy antes que todo lo demás

from h2olab.core.http import UrllibTransport
from h2olab.ui.app import build_context
from tests.fakes import PASSWORD, FakeServer, FixedLocator

# Documentos y nombres únicos por corrida, para poder repetir contra una base real
SUFFIX = str(int(time.time()) % 100000)
NEW_DOCUMENT = "9" + SUFFIX
NEW_NAME = f"PRUEBA Vereda {SUFFIX}"
POINT = f"PRUEBA Bocatoma {SUFFIX}"
DOUBLE_MUNICIPALITY = "Chía"


class Scenario:
    """Diferencias entre el doble y la base real."""

    municipality = DOUBLE_MUNICIPALITY


def pick(d, field, option):
    yield from d.tap(field, 0.6)
    yield from d.tap(option, 0.6)


def search(d, text):
    """Escribe en el buscador y espera a que la lista se filtre."""
    yield from d.type("search", text)
    yield 0.8
    yield from d.idle()


def log_in(d, email):
    yield from d.type("email", email)
    yield from d.type("password", PASSWORD)
    yield from d.tap("log-in", 0.5)
    yield from d.wait_for("Por analizar")


def check_login(d):
    yield from d.shot("01_ingreso")
    yield from d.tap("log-in")
    d.expect("Escriba su correo.")
    yield from d.type("email", "admin@prueba.test")
    yield from d.type("password", "clave-errada")
    yield from d.tap("log-in", 0.5)
    yield from d.wait_for("Correo o contraseña incorrectos.")
    yield from d.shot("02_ingreso_errado")
    yield from d.tap("Ajustes del servidor", 0.6)
    yield from d.tap("Probar conexión", 0.5)
    yield from d.wait_for("El servidor responde")
    yield from d.shot("03_ajustes")
    assert (yield from d.back()), "atrás desde ajustes debe volver al ingreso"
    d.expect("Iniciar sesión")


def register_first_sample(d):
    """Cliente nuevo, con departamento y municipio elegidos de las listas."""
    yield from d.tap("new-sample", 0.8)
    yield from d.type("documento", NEW_DOCUMENT)
    yield from d.type("punto_muestreo", POINT)
    yield from d.wait_for("Cliente nuevo")
    yield from d.tap("next")
    d.expect("Este cliente es nuevo: escriba su nombre.")
    yield from d.type("NombreCompleto", NEW_NAME)
    yield from d.shot("05_muestra_paso1")
    yield from d.tap("next", 0.8)
    yield from d.shot("06_muestra_paso2")
    yield from d.back()
    assert d.find("punto_muestreo").text == POINT, "atrás perdió lo escrito"
    assert d.find("NombreCompleto").text == NEW_NAME
    yield from d.tap("next", 0.8)
    yield from d.tap("id_departamento", 0.6)
    yield from d.shot("07_lista_departamentos")
    yield from d.back()
    yield from d.tap("id_departamento", 0.6)
    if not d.exists("Cundinamarca"):
        yield from d.type("option-search", "cundi")
    yield from d.tap("Cundinamarca", 0.8)
    yield from d.tap("id_municipio", 0.6)
    if not d.exists(Scenario.municipality):
        yield from d.type("option-search", "chia")
    yield from d.tap(Scenario.municipality, 0.6)
    yield from d.type("direccion", "PRUEBA Calle 4 # 2-10")
    d.expect("4.861234, -74.058765, 2560.4 m")
    yield from d.tap("next", 0.8)
    yield from d.shot("08_muestra_paso3")
    yield from d.tap("fecha_muestreo", 0.8)
    yield from d.shot("09_selector_fecha")
    yield from d.tap("previous-month", 0.6)
    yield from d.tap("day-15", 0.6)
    d.expect("/11/2026" if date.today().month == 12 else "15/")
    yield from d.tap("hora_muestreo", 0.8)
    yield from d.tap("hour-6", 0.5)
    yield from d.tap("minute-30", 0.5)
    yield from d.shot("10_selector_hora")
    yield from d.tap("accept-time", 0.6)
    d.expect("06:30")
    yield from d.tap("hora_muestreo", 0.8)
    yield from d.back(0.6)
    yield from pick(d, "tipo_muestra", "Compuesta")
    yield from d.tap("optional", 0.6)
    yield from d.type("Observaciones", "PRUEBA con lluvia")
    d.ctx.api._transport.offline = True
    yield from d.tap("save-sample", 0.8)
    yield from d.wait_for("Guardada en el teléfono.")
    d.expect("Sin conexión.")
    yield from d.shot("11_sin_conexion")
    d.ctx.api._transport.offline = False
    yield from d.tap("send-queue", 1.0)
    yield from d.wait_for("Todo está enviado.")
    yield from d.tap("tab-samples", 0.8)
    yield from d.wait_for("Con resultado")
    rows = [w for root in d_windows() for w in d._walk(root) if str(getattr(w, "test_id", "")).startswith("sample-")]
    yield from d.tap(rows[0].test_id, 0.8)
    yield from d.wait_for("Registrar resultado")
    d.expect(NEW_NAME)
    d.expect("Compuesta")
    yield from d.shot("12_detalle_muestra")


def d_windows():
    from kivy.core.window import Window
    return list(Window.children)


def register_quick_sample(d):
    """El camino corto medido: cliente existente y lugar ya propuesto."""
    yield from d.tap("tab-home", 0.8)
    yield from d.wait_for("Por analizar")
    d.taps = 0
    yield from d.tap("new-sample", 0.8)
    yield from d.type("documento", NEW_DOCUMENT)
    yield from d.type("punto_muestreo", f"{POINT} B")
    yield from d.wait_for(NEW_NAME)
    yield from d.tap("next", 0.8)
    yield from d.wait_for(Scenario.municipality)
    yield from d.type("direccion", "PRUEBA Carrera 1")
    yield from d.tap("next", 0.8)
    yield from d.tap("save-sample", 1.0)
    yield from d.wait_for("Registrar resultado")
    print(f"Toques para registrar una muestra: {d.taps}")
    assert d.taps <= 8, f"{d.taps} toques"


def check_live_irca(d):
    """IRCA mientras se escribe; necesita POST /resultados/vista-previa."""
    yield from d.type("turbiedad", "-3")
    yield from d.wait_for("número mayor o igual a 0")
    d.expect_absent("% IRCA")
    yield from d.type("turbiedad", "5")
    yield from d.wait_for("% IRCA")
    d.expect("No cumple. Aceptable: hasta 2 UNT")
    yield from d.shot("13_resultado_formulario")


def register_result(d):
    yield from d.tap("new-result", 0.8)
    yield from d.wait_for("Fecha del resultado")
    has_preview = d.ctx.api.preview_irca({"cloro": "1"}) is not None
    yield from d.type("cloro", "1,0")
    if has_preview:
        yield from check_live_irca(d)
    else:
        print("AVISO: el servidor no tiene vista previa del IRCA")
        yield from d.type("turbiedad", "5")
        yield from d.wait_for("El IRCA se calcula al guardar.")
    yield from d.back()
    d.expect("¿Salir sin guardar?")
    yield from d.tap("Cancelar", 0.6)
    yield from d.tap("save-result", 1.0)
    yield from d.wait_for("Valores medidos")
    d.expect("No apta para consumo")
    yield from d.shot("14_resultado_detalle")
    yield from d.tap("edit-result", 0.8)
    yield from d.wait_for("Fecha del resultado")
    yield from d.type("turbiedad", "1")
    yield from d.tap("save-result", 1.0)
    yield from d.wait_for("Apta para consumo")
    yield from d.wait_for("Cumple" if has_preview else "Valores medidos")
    yield from d.shot("15_resultado_apto")


def check_lists_and_deletes(d):
    yield from d.tap("tab-samples", 0.8)
    yield from d.wait_for("Con resultado")
    yield from search(d, SUFFIX)
    yield from d.shot("16_muestras")
    yield from d.tap("filter-resultado", 0.6)
    d.expect(f"{POINT} B")
    yield from d.tap("filter-pendientes", 0.6)
    d.expect_absent(f"{POINT} B")
    yield from d.tap("filter-resultado", 0.6)
    found = [w for root in d_windows() for w in d._walk(root) if str(getattr(w, "test_id", "")).startswith("sample-")]
    yield from d.tap(found[0].test_id, 0.8)
    yield from d.wait_for("Valores medidos")
    yield from d.tap("view-sample", 0.8)
    yield from d.wait_for("Editar muestra")
    yield from d.tap("delete-sample", 0.6)
    yield from d.tap("confirm", 1.0)
    yield from d.wait_for("tiene resultados registrados")
    yield from d.shot("17_no_se_puede_eliminar")
    yield from d.tap("edit-sample", 0.8)
    yield from d.type("punto_muestreo", f"{POINT} C")
    yield from d.tap("next", 0.8)
    yield from d.tap("next", 0.8)
    yield from d.tap("save-sample", 1.0)
    yield from d.wait_for(f"{POINT} C")
    yield from d.tap("view-result", 0.8)
    yield from d.wait_for("Valores medidos")
    yield from d.tap("delete-result", 0.6)
    yield from d.shot("18_confirmar_eliminar")
    yield from d.tap("confirm", 1.0)
    yield from d.wait_for("Registro eliminado.")
    yield from d.wait_for("No hay muestras que coincidan.")
    yield from d.tap("filter-todas", 0.6)
    yield from d.tap(found[0].test_id, 0.8)
    yield from d.wait_for("Registrar resultado")
    yield from d.tap("delete-sample", 0.6)
    yield from d.tap("confirm", 1.0)
    yield from d.wait_for("Registro eliminado.")


def export_results(d):
    yield from d.tap("tab-results", 0.8)
    yield from d.wait_for("Buscar")
    yield from d.shot("19_resultados")
    yield from d.tap("export", 1.0)
    yield from d.wait_for("Excel guardado en")
    yield from d.shot("20_excel")


def open_module(d, title):
    yield from d.tap("tab-more", 0.8)
    yield from d.tap(title, 0.8)
    yield from d.wait_for("Buscar")


def find_row_tool(d, prefix, name):
    """Identificador del icono de la fila cuyo título es name."""
    for row in [w for root in d_windows() for w in d._walk(root)]:
        if getattr(row, "test_id", "") and str(row.test_id).startswith("record-"):
            if any(getattr(child, "text", "") == name for child in d._walk(row)):
                return f"{prefix}-{row.test_id.split('-')[1]}"
    raise AssertionError(f"No hay fila {name}")


def manage_records(d):
    yield from d.tap("tab-more", 0.8)
    yield from d.shot("21_mas")
    # Clientes
    yield from open_module(d, "Clientes")
    yield from d.tap("new-record", 0.8)
    yield from d.tap("save-record")
    d.expect("Complete el campo documento.")
    yield from d.type("documento", "8" + SUFFIX)
    yield from d.type("NombreCompleto", f"PRUEBA Cliente {SUFFIX}")
    yield from pick(d, "Genero", "Femenino")
    yield from d.shot("22_cliente_formulario")
    yield from d.tap("save-record", 1.0)
    yield from d.wait_for(f"PRUEBA Cliente {SUFFIX}")
    yield from search(d, f"PRUEBA Cliente {SUFFIX}")
    yield from d.shot("23_clientes")
    yield from d.tap(find_row_tool(d, "delete", f"PRUEBA Cliente {SUFFIX}"), 0.6)
    yield from d.tap("confirm", 1.0)
    yield from d.wait_for("No hay registros.")
    # Encargados
    yield from open_module(d, "Encargados de muestra")
    yield from d.tap("new-record", 0.8)
    yield from d.type("Nombre_completo", f"PRUEBA Encargado {SUFFIX}")
    yield from pick(d, "Cargo", "Aprendiz")
    yield from pick(d, "Genero", "Masculino")
    yield from d.type("Correo", "encargado@prueba.test")
    yield from d.type("Telefono", "3000000000")
    yield from d.tap("save-record", 1.0)
    yield from d.wait_for(f"PRUEBA Encargado {SUFFIX}")
    yield from search(d, f"PRUEBA Encargado {SUFFIX}")
    yield from d.tap(find_row_tool(d, "delete", f"PRUEBA Encargado {SUFFIX}"), 0.6)
    yield from d.tap("confirm", 1.0)
    yield from d.wait_for("No hay registros.")
    # Parámetros: los de la resolución no se eliminan
    yield from open_module(d, "Parámetros")
    yield from d.shot("24_parametros")
    listed = {p["Nom_parametro"]: p for p in d.ctx.api.list_records("parametros")}
    for name, parameter in listed.items():
        if parameter["puntaje_irca"] is not None:
            assert not d.exists(f"delete-{parameter['id_parametro']}"), f"se puede eliminar {name}"
    yield from d.tap("new-record", 0.8)
    yield from d.type("Nom_parametro", f"PRUEBA Parametro {SUFFIX}")
    yield from d.type("Unidad_medida", "mg/L")
    yield from d.type("metodo", "PRUEBA")
    yield from d.type("minimo", "0")
    yield from d.type("maximo", "5")
    yield from d.tap("save-record", 1.0)
    yield from d.wait_for(f"PRUEBA Parametro {SUFFIX}")
    yield from search(d, f"PRUEBA Parametro {SUFFIX}")
    yield from d.tap(find_row_tool(d, "delete", f"PRUEBA Parametro {SUFFIX}"), 0.6)
    yield from d.tap("confirm", 1.0)
    yield from d.wait_for("No hay registros.")


def manage_users(d):
    name = f"PRUEBA Usuario {SUFFIX}"
    yield from open_module(d, "Usuarios")
    yield from d.tap("new-record", 0.8)
    yield from d.type("name", name)
    yield from d.type("email", f"u{SUFFIX}@prueba.test")
    yield from d.type("password", PASSWORD)
    yield from pick(d, "Tipo_usuario", "Administrativo")
    yield from d.tap("save-record", 1.0)
    yield from d.wait_for(name)
    yield from search(d, name)
    yield from d.tap(find_row_tool(d, "toggle", name), 0.6)
    yield from d.tap("confirm", 1.0)
    yield from d.wait_for("Deshabilitado")
    yield from d.shot("25_usuarios")
    yield from d.tap(find_row_tool(d, "delete", name), 0.6)
    yield from d.tap("confirm", 1.0)
    yield from d.wait_for("No hay registros.")


def check_failures(d):
    """Errores del servidor, GPS sin señal y cambio de tema; necesita el doble para provocarlos."""
    server = d.ctx.api._transport
    yield from d.tap("tab-home", 0.8)
    yield from d.wait_for("Por analizar")
    previous = d.ctx.settings.theme
    yield from d.tap("toggle-theme", 0.8)
    assert d.ctx.settings.theme != previous, "no cambió el tema"
    yield from d.wait_for("Por analizar")
    yield from d.tap("toggle-theme", 0.8)
    # El cambio de tema vuelve a cargar el inicio
    yield from d.wait_for("Por analizar")
    d.ctx.locator.failure = "No se dio permiso de ubicación: escríbala a mano."
    yield from d.tap("new-sample", 0.8)
    yield from d.type("documento", "1020")
    yield from d.type("punto_muestreo", "PRUEBA Punto")
    yield from d.wait_for("PRUEBA Acueducto El Roble")
    yield from d.tap("next", 0.8)
    d.expect("No se dio permiso de ubicación")
    yield from d.tap("next", 0.8)
    d.expect("Falta la latitud.")
    yield from d.type("direccion", "PRUEBA Calle 9")
    yield from d.type("latitud", "4,8")
    yield from d.type("longitud", "-74,05")
    yield from d.type("altitud", "2600")
    yield from d.shot("29_gps_a_mano")
    yield from d.tap("next", 0.8)
    server.fail_next[("POST", "/api/muestras")] = (422, {
        "mensaje": "Revise los datos enviados.", "errores": {"direccion": "La dirección ya no es válida."}})
    yield from d.tap("save-sample", 1.0)
    d.expect("La dirección ya no es válida.")
    d.expect("Revise los campos marcados.")
    yield from d.tap("next", 0.8)
    server.fail_next[("POST", "/api/muestras")] = (500, {"mensaje": "SQLSTATE[42000]", "idError": "a3f9c2"})
    yield from d.tap("save-sample", 1.0)
    d.expect("El servidor no pudo recibirla; se reintentará.")
    d.expect_absent("SQLSTATE")
    yield from d.tap("discard-0", 0.6)
    yield from d.tap("confirm", 0.8)
    d.expect("Todo está enviado.")
    yield from d.tap("new-sample", 0.8)
    yield from d.type("punto_muestreo", "PRUEBA Punto")
    yield from d.tap("next", 0.8)
    # Atrás hasta salir del formulario y volver a entrar: no se pierde lo escrito
    yield from d.back()
    yield from d.back()
    yield from d.tap("tab-home", 0.8)
    yield from d.wait_for("Por analizar")
    yield from d.tap("new-sample", 0.8)
    assert d.find("punto_muestreo").text == "PRUEBA Punto", "se perdió el borrador"
    yield from d.back()
    server.offline = True
    yield from d.tap("tab-samples", 0.8)
    yield from d.wait_for("Sin conexión.")
    yield from d.shot("30_lista_sin_conexion")
    server.offline = False
    yield from d.tap("retry", 0.8)
    yield from d.wait_for("Con resultado")
    d.expect_absent("Sin conexión.")


def log_out(d):
    yield from d.tap("tab-more", 0.8)
    yield from d.tap("log-out", 0.8)
    assert d.find("email").text == "" and d.find("password").text == "", "quedaron datos del ingreso"
    assert not d.ctx.session.is_open


def check_secondary_admin(d):
    yield from log_in(d, "segundo@prueba.test")
    yield from open_module(d, "Usuarios")
    d.expect("Solo un administrador puede cambiarlo.")
    yield from d.shot("26_usuarios_admin_secundario")
    yield from d.back()
    d.expect("Cerrar sesión")
    yield from log_out(d)


def check_staff(d):
    yield from log_in(d, "administrativo@prueba.test")
    assert not d.exists("new-sample"), "el Administrativo no registra muestras"
    yield from d.shot("27_inicio_administrativo")
    yield from d.tap("tab-samples", 0.8)
    yield from d.wait_for("Con resultado")
    assert not d.exists("new-sample")
    rows = [w for root in d_windows() for w in d._walk(root) if str(getattr(w, "test_id", "")).startswith("sample-")]
    yield from d.tap("filter-pendientes", 0.6)
    rows = [w for root in d_windows() for w in d._walk(root) if str(getattr(w, "test_id", "")).startswith("sample-")]
    yield from d.tap(rows[0].test_id, 0.8)
    yield from d.wait_for("Editar muestra")
    assert not d.exists("delete-sample"), "el Administrativo no elimina muestras"
    assert d.exists("new-result")
    yield from d.back()
    yield from d.tap("tab-more", 0.8)
    assert not d.exists("Clientes") and not d.exists("Usuarios"), "el Administrativo ve los módulos"
    assert (yield from d.back()), "atrás en Más vuelve a Inicio"
    yield from d.wait_for("Hola,")
    assert not (yield from d.back()), "atrás en Inicio lo atiende el sistema"


def check_expired_session(d):
    d.ctx.session.token = "vencido"
    yield from d.tap("tab-results", 1.0)
    yield from d.wait_for("Su sesión terminó. Ingrese de nuevo.")
    d.expect("Iniciar sesión")
    yield from d.shot("28_sesion_vencida")


def scenario(d):
    yield 0.5
    yield from check_login(d)
    yield from log_in(d, "admin@prueba.test")
    yield from d.shot("04_inicio")
    for part in (register_first_sample, register_quick_sample, register_result, check_lists_and_deletes,
                 export_results, manage_records, manage_users, check_failures, log_out, check_secondary_admin,
                 check_staff, check_expired_session):
        if part is check_failures and not isinstance(d.ctx.api._transport, FakeServer):
            continue
        yield from part(d)
        print(f"ok {part.__name__}", flush=True)


class SwitchableTransport(UrllibTransport):
    """Servidor real que se puede 'desconectar' para probar el aviso."""

    offline = False

    def send(self, method, url, headers, body=None):
        if self.offline:
            url = "http://127.0.0.1:1/"
        return super().send(method, url, headers, body)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--theme", default="light", choices=("light", "dark"))
    parser.add_argument("--shots")
    parser.add_argument("--real", metavar="URL")
    options = parser.parse_args()

    with tempfile.TemporaryDirectory() as data_dir:
        os.environ["H2OLAB_EXPORT_DIR"] = data_dir
        transport = SwitchableTransport() if options.real else FakeServer()
        ctx = build_context(data_dir, transport=transport, locator=FixedLocator())
        ctx.settings.save_theme(options.theme)
        if options.real:
            ctx.settings.save_server_url(options.real)
            Scenario.municipality = "CHIA"
        driver = Driver(ctx, options.shots, f"{options.theme}_")
        driver.wait_for_requests()
        error = run_scenario(driver, scenario)
    if error:
        print(error)
        return 1
    print("RECORRIDO COMPLETO")
    return 0


if __name__ == "__main__":
    sys.exit(main())
