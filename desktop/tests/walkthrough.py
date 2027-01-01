"""Recorrido con clics y guardados contra el servidor real y la base temporal.

    python -m tests.server preparar
    python -m tests.walkthrough <ciclo|modulos|roles|errores|tamanos> [escala] [carpeta_capturas]
    python -m tests.server borrar

Cada parte abre su propio `php -S` (8051; 8052 para la clave de base errada). Las partes usan la
misma base: correrlas en serie.
"""

import sys
import tempfile
from pathlib import Path

from tests.driver import Driver, isolate
from tests.server import PASSWORD, USERS, PhpServer, run_sql, DATABASE

PORT, BROKEN_PORT, CLOSED_PORT = 8051, 8052, 8059
ADMIN, SECONDARY, STAFF = (email for _name, email, _role in USERS)
MEASURES = {"cloro": "0,1", "turbiedad": "5", "color": "10", "coliformes": "0", "ecoli": "0", "ph": "7",
            "conductividad": "2000"}


def step(text):
    print(f"  ok  {text}", flush=True)


def count(table, where="1=1"):
    return int(run_sql(f"SELECT COUNT(*) FROM {table} WHERE {where}", DATABASE).strip())


class Walk(Driver):
    def __init__(self, window, shots):
        super().__init__(window, shots)
        self.folder = None

    def enter(self, email, password=PASSWORD):
        self.wait(lambda: self.route == "login", "el ingreso")
        self.log_in(email, password)
        self.wait_view("home")

    def leave(self):
        self.click(self.window.shell.logout_button)
        self.wait(lambda: self.route == "login", "el ingreso")

    def go(self, key, route=None):
        self.nav(key)
        self.wait_view(route or key)

    def module(self, key):
        self.go(key, "records")
        self.wait(lambda: self.view.module.path == key and self.view.loaded, key)

    def save(self, route):
        self.click(self.view.save_button)
        self.wait_view(route)
        self.wait_notice("Los cambios se guardaron.")

    def delete(self, key):
        self.window.notifier.clear()
        self.row_action(key, "delete")
        self.confirm()
        self.wait_notice("Registro eliminado.")
        self.wait(lambda: key not in self.view.table.row_actions, "la lista sin el registro")

    def create_sample(self, client="PRUEBA Cliente Uno", document="900100", point="PRUEBA tanque principal"):
        self.go("samples")
        before = set(self.view.table.row_actions)
        self.click(self.view.new_button)
        self.wait_view("sample_form")
        self.type("documento", document)
        self.wait(lambda: self.view.draft.client_name is not None or self.view.fields["NombreCompleto"]
                  .entry.cget("state") == "normal", "la consulta del documento")
        self.pump(1)
        if self.view.fields["NombreCompleto"].entry.cget("state") == "normal":
            self.type("NombreCompleto", client)
        self.type("punto_muestreo", point)
        self.select("id_departamento", "Cundinamarca")
        self.wait(lambda: self.view.fields["id_municipio"]._choices, "los municipios")
        self.select("id_municipio", "Calera")
        for name, value in (("direccion", "PRUEBA vereda 1"), ("latitud", "4.72"), ("longitud", "-73.97"),
                            ("altitud", "2700")):
            self.type(name, value)
        self.save("samples")
        self.wait(lambda: set(self.view.table.row_actions) - before, "la muestra en la lista")
        return (set(self.view.table.row_actions) - before).pop()

    def register_result(self, sample_id, values=MEASURES):
        self.go("samples")
        self.row_action(sample_id, "register")
        self.wait_view("result_form")
        for name, value in values.items():
            self.type(name, value)
        self.wait(lambda: self.view.summary.level_label, "el IRCA en vivo")

    def download(self, button, pattern, signature):
        self.window.notifier.clear()
        self.click(button)
        self.wait_notice("Archivo guardado")
        found = max((self.folder / "descargas").glob(pattern), key=lambda path: path.stat().st_mtime)
        assert found.read_bytes().startswith(signature), found
        return found


def run_cycle(walk):
    walk.wait(lambda: walk.route == "login", "el ingreso")
    walk.shot("01-login")
    walk.log_in(ADMIN, "clave-que-no-es")
    walk.wait(lambda: walk.view.fields["password"].error, "el rechazo")
    step("clave errada: " + walk.view.fields["password"].error)
    walk.enter(ADMIN)
    walk.shot("02-inicio")
    sample_id = walk.create_sample()
    walk.shot("03-muestras")
    step(f"muestra {sample_id} creada con cliente nuevo")

    walk.row_action(sample_id, "edit")
    walk.wait_view("sample_form")
    walk.type("direccion", "PRUEBA vereda editada")
    walk.save("samples")
    assert count("muestra", "direccion='PRUEBA vereda editada'") >= 1
    step("muestra editada")

    walk.register_result(sample_id)
    walk.shot("04-resultado-formulario")
    live = walk.view.summary.value.cget("text")
    walk.save("result")
    assert walk.view.summary.value.cget("text") == live
    walk.shot("05-resultado-detalle")
    step(f"resultado guardado, IRCA {live} % igual al de la vista previa, {walk.view.summary.level_label}")
    pdf = walk.download(walk.view.report_button, "resultado-*.pdf", b"%PDF")
    step(f"informe PDF real {pdf.name}, {pdf.stat().st_size} bytes")

    walk.click(walk.view.edit_button)
    walk.wait_view("result_form")
    walk.type("cloro", "1")
    walk.type("conductividad", "500")
    walk.wait(lambda: walk.view.summary.value.cget("text") != live, "el IRCA nuevo")
    walk.save("result")
    step(f"resultado editado, IRCA {walk.view.summary.value.cget('text')} %")

    walk.go("results")
    walk.shot("06-resultados")
    book = walk.download(walk.view.export_button, "Resultados*.xlsx", b"PK")
    step(f"Excel real {book.name}, {book.stat().st_size} bytes")

    walk.go("samples")
    walk.row_action(sample_id, "delete")
    walk.confirm()
    walk.wait(lambda: "resultado" in (walk.notice or "").lower(), "el motivo")
    walk.shot("07-no-elimina-muestra-con-resultado")
    step("muestra con resultado no se elimina: " + walk.notice)

    walk.go("results")
    result_id = max(walk.view.table.row_actions)
    walk.delete(result_id)
    step("resultado eliminado")
    walk.go("samples")
    walk.delete(sample_id)
    assert count("resultado r LEFT JOIN muestra m ON m.id_muestra=r.id_muestra", "m.id_muestra IS NULL") == 0
    step("muestra eliminada; sin resultados huérfanos")


def run_modules(walk):
    walk.enter(ADMIN)
    walk.module("clientes")
    new = lambda: (walk.click(walk.view.new_button), walk.wait_view("record_form"))

    def create(**values):
        before = set(walk.view.table.row_actions)
        new()
        choices = values.pop("choices", {})
        for name, caption in choices.items():
            walk.select(name, caption)
        for name, value in values.items():
            walk.type(name, value)
        walk.save("records")
        walk.wait(lambda: set(walk.view.table.row_actions) - before, "el registro nuevo")
        return (set(walk.view.table.row_actions) - before).pop()

    def edit(key, field, value):
        walk.window.notifier.clear()
        walk.row_action(key, "edit")
        walk.wait_view("record_form")
        walk.type(field, value)
        walk.save("records")

    key = create(documento="900200", NombreCompleto="PRUEBA Cliente Dos")
    edit(key, "NombreCompleto", "PRUEBA Cliente Dos editado")
    walk.shot("10-clientes")
    walk.delete(key)
    step("clientes: crear, editar, eliminar")

    walk.module("encargados")
    key = create(Nombre_completo="PRUEBA Encargada", Correo="encargada@h2olab.test", Telefono="3000000000",
                 choices={"Cargo": "Instructor", "Genero": "Femenino"})
    edit(key, "Telefono", "3111111111")
    walk.shot("11-encargados")
    walk.delete(key)
    step("encargados: crear, editar, eliminar")

    walk.module("parametros")
    protected = [row for row, buttons in walk.view.table.row_actions.items() if "delete" not in buttons]
    key = create(Nom_parametro="PRUEBA Dureza", Unidad_medida="mg/L", metodo="PRUEBA Titulación", minimo="0",
                 maximo="300")
    walk.shot("12-parametros")
    edit(key, "maximo", "250")
    walk.delete(key)
    step(f"parámetros: crear, editar, eliminar; {len(protected)} de la resolución sin botón Eliminar")
    walk.row_action(protected[0], "edit")
    walk.wait_view("record_form")
    assert walk.view.fields["puntaje_irca"].entry.cget("state") == "readonly"
    walk.save("records")
    step("parámetro de la resolución: se edita y su puntaje es de solo lectura")

    walk.module("usuarios")
    key = create(name="PRUEBA Temporal", email="temporal@h2olab.test", password=PASSWORD,
                 choices={"Tipo_usuario": "Administrativo"})
    edit(key, "name", "PRUEBA Temporal editado")
    for expected in (1, 0):
        walk.window.notifier.clear()
        walk.row_action(key, "toggle")
        walk.confirm()
        walk.wait_notice("Los cambios se guardaron.")
        walk.wait(lambda: walk.view.loaded, "la lista")
        assert count("users", f"id={key} AND estado={expected}") == 1
    walk.shot("13-usuarios")
    walk.delete(key)
    assert count("users", "email='temporal@h2olab.test'") == 0
    step("usuarios: crear, editar, deshabilitar, habilitar, eliminar")

    walk.create_sample("PRUEBA Cliente Con Muestra", "900300", "PRUEBA pozo")
    walk.module("clientes")
    client = int(run_sql("SELECT idCliente FROM usuario_cliente WHERE documento='900300'", DATABASE).strip())
    walk.row_action(client, "delete")
    walk.confirm()
    walk.wait(lambda: "muestra" in (walk.notice or "").lower(), "el motivo")
    assert count("usuario_cliente", "documento='900300'") == 1
    step("cliente con muestras no se elimina: " + walk.notice)


def run_roles(walk):
    walk.enter(SECONDARY)
    walk.module("usuarios")
    admin = int(run_sql(f"SELECT id FROM users WHERE email='{ADMIN}'", DATABASE).strip())
    assert sorted(walk.view.table.row_actions[admin]) == ["locked"]
    walk.row_action(admin, "locked")
    walk.shot("20-secundario-usuarios")
    step("rol 1: el administrador está bloqueado: " + walk.notice)
    sample_id = walk.create_sample("PRUEBA Cliente Roles", "900400", "PRUEBA nacimiento")
    step("rol 1: crea muestras")
    walk.leave()

    walk.enter(STAFF)
    walk.shot("21-administrativo-inicio")
    assert not {"clientes", "usuarios", "parametros", "encargados"} & set(walk.window.shell.items)
    walk.go("samples")
    assert not hasattr(walk.view, "new_button")
    assert sorted(walk.view.table.row_actions[sample_id]) == ["edit", "register"]
    walk.shot("22-administrativo-muestras")
    walk.register_result(sample_id)
    walk.save("result")
    step("rol 2: sin módulos ni crear o eliminar muestras; registra resultados")
    step("rol 2: informe PDF " + walk.download(walk.view.report_button, "resultado-*.pdf", b"%PDF").name)
    walk.leave()

    walk.enter(SECONDARY)
    walk.go("results")
    walk.row_action(max(walk.view.table.row_actions), "view")
    walk.wait_view("result")
    step("rol 1: informe PDF " + walk.download(walk.view.report_button, "resultado-*.pdf", b"%PDF").name)
    run_sql(f"UPDATE users SET Tipo_usuario=2 WHERE email='{SECONDARY}'", DATABASE)
    walk.nav("clientes")
    walk.wait(lambda: "clientes" not in walk.window.shell.items, "el menú del rol nuevo")
    walk.shot("23-rol-cambiado")
    run_sql(f"UPDATE users SET Tipo_usuario=1 WHERE email='{SECONDARY}'", DATABASE)
    step("rol cambiado con la sesión abierta: " + walk.notice)


def run_errors(walk, configure):
    walk.wait(lambda: walk.route == "login", "el ingreso")
    configure(f"http://127.0.0.1:{CLOSED_PORT}")
    walk.log_in(ADMIN, PASSWORD)
    walk.wait(lambda: walk.notice, "el aviso")
    walk.shot("30-servidor-apagado")
    step("servidor apagado: " + walk.notice)

    with PhpServer(BROKEN_PORT, DB_PASSWORD="clave-errada") as broken:
        configure(broken.url)
        walk.window.notifier.clear()
        walk.view.fields["password"].set("")
        walk.log_in(ADMIN, PASSWORD)
        walk.wait(lambda: walk.notice, "el aviso")
        walk.shot("31-clave-de-base-errada")
        assert "SQL" not in walk.notice and "Access denied" not in walk.notice
        step("clave de base errada: " + walk.notice)

    configure(f"http://127.0.0.1:{PORT}")
    walk.view.fields["password"].set("")
    walk.enter(ADMIN)
    walk.window.ctx.api.log_out(walk.window.ctx.session.token)
    walk.nav("samples")
    walk.wait(lambda: walk.route == "login", "el ingreso")
    walk.shot("32-sesion-terminada")
    step("token revocado: " + walk.notice)

    walk.click(walk.view.settings_button)
    walk.wait(lambda: walk.route == "settings", "los ajustes")
    walk.type("server", f"127.0.0.1:{CLOSED_PORT}")
    walk.click(walk.view.test_button)
    walk.wait(lambda: "No hay respuesta" in walk.view.result.cget("text"), "la respuesta")
    step("probar dirección errada: " + walk.view.result.cget("text"))
    walk.type("server", f"127.0.0.1:{PORT}")
    walk.click(walk.view.test_button)
    walk.wait(lambda: "responde." in walk.view.result.cget("text"), "la respuesta")
    walk.shot("33-ajustes")
    step("probar dirección buena: " + walk.view.result.cget("text"))
    walk.click(walk.view.save_button)
    walk.wait(lambda: walk.route == "login", "el ingreso")
    walk.enter(ADMIN)
    step("ajustes guardados e ingreso")


def run_sizes(walk, factor):
    """Ventana como en 1366x768 con la escala de Windows pedida, en ambos temas."""
    import customtkinter as ctk

    window = walk.window
    screen = ctk.ScalingTracker.get_window_scaling(window)
    ctk.set_widget_scaling(factor / screen)
    ctk.set_window_scaling(factor / screen)
    # Alto útil: 768 menos la barra de tareas (48) y la de título (31), ambas escaladas
    width, height = 1366, 768 - round(79 * factor)
    walk.pump(0.5)
    window.minsize(1, 1)
    window.geometry(f"{round(width / factor)}x{round(height / factor)}+0+0")
    walk.pump(1)
    tag = f"{round(factor * 100)}"

    def capture(name):
        walk.pump(0.6)
        walk.shot(f"{tag}-{name}-claro")
        window.toggle_theme()
        walk.pump(0.6)
        walk.shot(f"{tag}-{name}-oscuro")
        window.toggle_theme()
        # Al cambiar de tema, Windows oculta y vuelve a mostrar la ventana
        walk.pump(0.6)

    walk.wait(lambda: walk.route == "login", "el ingreso")
    capture("ingreso")
    walk.assert_visible(walk.view.button)
    walk.enter(ADMIN)
    capture("inicio")
    sample_id = walk.create_sample(f"PRUEBA Cliente {tag}", f"9005{tag}", f"PRUEBA punto {tag}")
    capture("muestras")
    walk.register_result(sample_id)
    capture("resultado-formulario")
    walk.save("result")
    capture("resultado-detalle")
    walk.go("samples")
    walk.click(walk.view.new_button)
    walk.wait_view("sample_form")
    capture("muestra-formulario")
    walk.module("parametros")
    capture("parametros")
    walk.module("usuarios")
    capture("usuarios")
    walk.go("results")
    capture("resultados")
    step(f"pantallas a {tag} %: {window.winfo_width()}x{window.winfo_height()} px")


def main(part, factor=1.25, shots=None):
    from labdesk.application import build_window, configure_logging

    folder = Path(tempfile.mkdtemp(prefix="h2olab-recorrido-"))
    url = f"http://127.0.0.1:{PORT}"
    isolate(folder, url)
    configure_logging()
    with PhpServer(PORT):
        window = build_window()
        walk = Walk(window, shots or folder / "capturas")
        walk.folder = folder
        parts = {"ciclo": lambda: run_cycle(walk), "modulos": lambda: run_modules(walk),
                 "roles": lambda: run_roles(walk),
                 "errores": lambda: run_errors(walk, window.ctx.settings.save_server_url),
                 "tamanos": lambda: run_sizes(walk, factor)}
        try:
            parts[part]()
        except BaseException:
            walk.shot(f"fallo-{part}")
            raise
        finally:
            window.destroy()
    log = (folder / "h2olab.log")
    traces = log.read_text(encoding="utf-8").count("Traceback") if log.exists() else 0
    print(f"{part}: OK, trazas en el registro: {traces}, carpeta {folder}", flush=True)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 1.25, *sys.argv[3:4])
