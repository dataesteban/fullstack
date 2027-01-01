"""La ventana real, manejada con clics, contra un doble de la API en memoria."""

import json
import os
import tempfile
import unittest
from pathlib import Path

from tests import load_fake_api
from tests.driver import Driver, isolate

from labdesk.application import build_window
from labdesk.window import ROLE_CHANGED
from labdesk.views.base import STILL_SENDING
from labdesk.views.records import ADMIN_ONLY

fakes = load_fake_api()
ADMIN, SECONDARY, STAFF = "admin@prueba.test", "segundo@prueba.test", "administrativo@prueba.test"
MODULE_KEYS = ("clientes", "usuarios", "parametros", "encargados")
VALUES = {"cloro": "0,1", "turbiedad": "5", "color": "10", "ph": "7", "coliformes": "0", "ecoli": "0"}


class ReportServer(fakes.FakeServer):
    """El doble del móvil más el informe PDF."""

    PDF = b"%PDF-1.7 informe de prueba"

    def __init__(self):
        super().__init__()
        self.has_report = True

    def _route(self, method, path, payload, headers):
        if path.endswith("/informe") and self.has_report:
            return 200, self.PDF
        return super()._route(method, path, payload, headers)


class AppTestCase(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        saved = dict(os.environ)
        self.addCleanup(lambda: (os.environ.clear(), os.environ.update(saved)))
        isolate(self.folder, "http://servidor.prueba")
        self.server = ReportServer()
        self.jobs = None
        self.window = build_window(self.server, execute=self.execute)
        self.addCleanup(self.close_window)
        # Las partes corren a la vez y se quitan el foco: cada prueba decide cuándo "se vuelve" a la ventana
        self.window.has_focus = lambda: True
        self.app = Driver(self.window)

    def close_window(self):
        for pending in self.window.tk.call("after", "info"):
            # Por tk y no por after_cancel, que borra el comando de otro widget y hace fallar destroy
            self.window.tk.call("after", "cancel", pending)
        self.window.destroy()

    def execute(self, job):
        """Al instante, salvo que una prueba retenga las respuestas en self.jobs."""
        if self.jobs is None:
            job()
        else:
            self.jobs.append(job)

    def enter(self, email=ADMIN):
        self.app.wait(lambda: self.app.route == "login", "el ingreso")
        self.app.log_in(email, fakes.PASSWORD)
        self.app.wait_view("home")

    def open_route(self, key, route=None):
        self.app.nav(key)
        self.app.wait_view(route or key)

    def open_module(self, key):
        self.open_route(key, "records")
        self.app.wait(lambda: self.app.view.module.path == key, f"el módulo {key}")

    def payload_of(self, method, path):
        return next(body for m, p, body in reversed(self.server.calls) if (m, p) == (method, path))


class SessionTest(AppTestCase):
    def test_empty_login_marks_both_fields_without_calling(self):
        self.app.wait(lambda: self.app.route == "login", "el ingreso")

        self.app.click(self.app.view.button)

        self.assertTrue(self.app.view.fields["email"].error)
        self.assertTrue(self.app.view.fields["password"].error)
        self.assertEqual(self.server.calls, [])

    def test_wrong_password_shows_the_server_reason_and_clears_it(self):
        self.app.wait(lambda: self.app.route == "login", "el ingreso")

        self.app.log_in(ADMIN, "otra-clave")

        self.app.wait(lambda: self.app.view.fields["password"].error, "el error")
        self.assertIn("incorrectos", self.app.view.fields["password"].error)
        self.assertEqual(self.app.view.fields["password"].get(), "")

    def test_enter_key_logs_in_and_logout_leaves_nothing_written(self):
        self.app.wait(lambda: self.app.route == "login", "el ingreso")
        self.app.type("email", ADMIN)
        self.app.type("password", fakes.PASSWORD)
        self.app.press_key(self.app.view.fields["password"].entry)
        self.app.wait_view("home")

        self.app.click(self.window.shell.logout_button)

        self.app.wait(lambda: self.app.route == "login", "el ingreso")
        self.assertEqual(self.app.view.fields["email"].get(), "")
        self.assertEqual(self.app.view.fields["password"].get(), "")
        self.assertEqual(self.server.tokens, {})
        self.assertNotIn(fakes.PASSWORD, "".join(p.read_text("utf-8") for p in self.folder.glob("*.json")))

    def test_expired_session_returns_to_login_with_notice(self):
        self.enter()
        self.server.tokens.clear()

        self.app.nav("samples")

        self.app.wait(lambda: self.app.route == "login", "el ingreso")
        self.assertIn("Su sesión terminó", self.app.notice)

    def test_server_off_shows_offline_and_retry_recovers(self):
        self.enter()
        self.server.offline = True
        self.app.nav("samples")
        self.app.wait(lambda: self.app.view.retry_button, "reintentar")
        self.assertIn("No hay conexión", self.app.notice)
        self.assertIn("Sin conexión", self.window.shell.status.cget("text"))

        self.server.offline = False
        self.app.click(self.app.view.retry_button)

        self.app.wait(lambda: self.app.view.loaded, "la lista")
        self.assertIn("Servidor conectado", self.window.shell.status.cget("text"))

    def test_server_failure_shows_only_the_support_code(self):
        self.enter()
        failure = {"mensaje": "SQLSTATE[HY000] [1045]", "idError": "a1b2"}
        self.server.fail_next[("GET", "/api/muestras")] = (500, failure)

        self.app.nav("samples")

        self.app.wait_notice("Código de soporte: a1b2.")
        self.assertNotIn("SQLSTATE", self.app.notice)

    def test_unexpected_exception_is_never_shown_raw(self):
        self.enter()

        with self.assertLogs("h2olab", "ERROR"):
            self.window.report_callback_exception(KeyError, KeyError("nom_bd"), None)

        self.assertEqual(self.app.notice, "Tuvimos un problema. Intente de nuevo.")

    def test_server_address_is_saved_from_the_settings_screen(self):
        self.app.wait(lambda: self.app.route == "login", "el ingreso")
        self.app.click(self.app.view.settings_button)
        self.app.wait(lambda: self.app.route == "settings", "los ajustes")

        self.app.type("server", "10.1.1.9")
        self.app.click(self.app.view.save_button)

        self.app.wait(lambda: self.app.route == "login", "el ingreso")
        self.assertIn("http://10.1.1.9:8000", (self.folder / "config.ini").read_text("utf-8"))

    def test_theme_is_remembered(self):
        self.enter()

        self.app.click(self.window.shell.theme_button)

        preferences = json.loads((self.folder / "preferences.json").read_text("utf-8"))
        self.assertEqual(preferences["theme"], "dark")


class ReviewFindingsTest(AppTestCase):
    """Fallas que encontró la revisión del móvil y no deben repetirse aquí."""

    def test_role_change_redraws_the_menu_after_a_403(self):
        self.enter(SECONDARY)
        self.server.users[1]["Tipo_usuario"] = 2
        self.server.fail_next[("GET", "/api/clientes")] = (403, {"mensaje": "No tiene permiso."})

        self.app.nav("clientes")

        self.app.wait(lambda: "clientes" not in self.window.shell.items, "el menú nuevo")
        self.assertEqual(self.app.route, "home")
        self.assertEqual(self.app.notice, ROLE_CHANGED)

    def test_403_without_role_change_keeps_the_screen_and_the_reason(self):
        self.enter()
        self.server.fail_next[("GET", "/api/clientes")] = (403, {"mensaje": "No tiene permiso."})

        self.app.nav("clientes")

        self.app.wait(lambda: self.server.count("GET", "/api/perfil"), "la consulta del perfil")
        self.assertEqual((self.app.route, self.app.notice), ("records", "No tiene permiso."))

    def test_a_save_in_progress_does_not_block_another_record_in_silence(self):
        self.enter()
        self.open_module("clientes")
        self.app.row_action(1, "edit")
        self.app.wait_view("record_form")
        self.jobs = []
        self.app.click(self.app.view.save_button)

        self.app.view.save()
        self.assertEqual((len(self.jobs), self.app.notice), (1, STILL_SENDING))

        self.app.view.dirty = False
        self.window.navigate("record_form", module="clientes")
        self.app.type("documento", "888")
        self.app.type("NombreCompleto", "PRUEBA Otro")
        self.app.click(self.app.view.save_button)
        self.assertEqual(len(self.jobs), 2)

    def test_a_200_that_is_not_excel_saves_no_file(self):
        self.server.excel = b"<html>aviso del hosting</html>"
        self.enter()
        self.open_route("results")

        self.app.click(self.app.view.export_button)

        self.app.wait_notice("no devolvió un archivo de Excel")
        self.assertFalse((self.folder / "descargas").exists())

    def test_request_limit_shows_the_server_message(self):
        self.enter()
        message = "Demasiadas solicitudes. Espere un minuto."
        self.server.fail_next[("GET", "/api/muestras")] = (429, {"mensaje": message})

        self.app.nav("samples")

        self.app.wait_notice(message)


class KeyboardTest(AppTestCase):
    def test_ctrl_k_goes_to_search_and_f5_reloads(self):
        self.enter()
        self.open_route("samples")

        self.app.press_key(self.window, "<Control-k>")
        self.assertIn(str(self.window.shell.search), str(self.window.focus_lastfor()))

        before = self.server.count("GET", "/api/muestras")
        self.app.press_key(self.window, "<F5>")
        self.app.wait(lambda: self.server.count("GET", "/api/muestras") == before + 1, "la recarga")


class SampleTest(AppTestCase):
    def open_new_sample(self):
        self.open_route("samples")
        self.app.click(self.app.view.new_button)
        self.app.wait_view("sample_form")

    def fill_sample(self, document):
        self.app.type("documento", document)
        self.app.type("punto_muestreo", "PRUEBA Bocatoma")
        self.app.select("id_departamento", "Antioquia")
        self.app.wait(lambda: self.app.view.fields["id_municipio"]._choices, "los municipios")
        self.app.select("id_municipio", "envigado")
        self.app.type("direccion", "PRUEBA vereda")
        for name, value in (("latitud", "4.8"), ("longitud", "-74.0"), ("altitud", "2500")):
            self.app.type(name, value)

    def test_new_client_needs_a_name_and_is_saved_with_it(self):
        self.enter()
        self.open_new_sample()
        self.fill_sample("555")

        self.app.click(self.app.view.save_button)
        self.app.wait(lambda: self.app.view.fields["NombreCompleto"].error, "el error del nombre")
        self.assertEqual(self.server.count("POST", "/api/muestras"), 0)

        self.app.type("NombreCompleto", "PRUEBA Cliente Nuevo")
        self.app.click(self.app.view.save_button)

        self.app.wait_view("samples")
        sent = self.payload_of("POST", "/api/muestras")
        self.assertEqual(sent["NombreCompleto"], "PRUEBA Cliente Nuevo")
        self.assertEqual(sent["id_municipio"], 102)
        self.assertEqual(self.app.notice, "Los cambios se guardaron.")

    def test_registered_client_name_is_filled_and_read_only(self):
        self.enter()
        self.open_new_sample()

        self.app.type("documento", "1020")

        name = lambda: self.app.view.fields["NombreCompleto"]
        self.app.wait(lambda: name().get() == "PRUEBA Acueducto El Roble", "el nombre")
        self.assertEqual(name().entry.cget("state"), "readonly")

    def test_bad_date_is_marked_without_calling(self):
        self.enter()
        self.open_new_sample()
        self.fill_sample("1020")
        self.app.type("fecha_muestreo", "31/02/2026")

        self.app.click(self.app.view.save_button)

        self.assertIn("DD/MM/AAAA", self.app.view.fields["fecha_muestreo"].error)
        self.assertEqual(self.server.count("POST", "/api/muestras"), 0)

    def test_second_click_while_saving_does_not_repeat_it(self):
        self.enter()
        self.open_new_sample()
        self.fill_sample("1020")
        self.app.wait(lambda: self.app.view.draft.client_name, "el cliente")
        self.jobs = []

        self.app.click(self.app.view.save_button)
        self.app.view.save()

        self.assertEqual(len(self.jobs), 1)
        self.assertEqual(self.app.view.save_button.cget("state"), "disabled")
        self.jobs.pop()()
        self.jobs = None
        self.app.wait_view("samples")
        self.assertEqual(self.server.count("POST", "/api/muestras"), 1)

    def test_leaving_with_changes_asks_first(self):
        self.enter()
        self.open_new_sample()
        self.app.type("punto_muestreo", "PRUEBA")

        self.app.nav("home")

        self.app.wait(lambda: self.app.dialog, "la pregunta")
        self.assertEqual(self.app.route, "sample_form")
        self.app.confirm()
        self.app.wait_view("home")

    def test_edit_keeps_the_values_and_sends_the_whole_sample(self):
        self.enter()
        self.open_route("samples")
        self.app.row_action(2, "edit")
        self.app.wait_view("sample_form")

        self.app.type("direccion", "PRUEBA nueva dirección")
        self.app.click(self.app.view.save_button)

        self.app.wait_view("samples")
        sent = self.payload_of("PUT", "/api/muestras/2")
        self.assertEqual((sent["direccion"], sent["punto_muestreo"]), ("PRUEBA nueva dirección", "Grifo de la escuela"))
        self.assertNotIn("NombreCompleto", sent)

    def test_delete_shows_why_it_cannot_and_then_deletes(self):
        self.server.results.append({"id_resultado": 1, "id_muestra": 1, "irca": 0.0, "nivel_riesgo": "sin riesgo",
                                    "resultado": "APTO"})
        self.enter()
        self.open_route("samples")

        self.app.row_action(1, "delete")
        self.app.confirm()
        self.app.wait_notice("tiene resultados")

        self.app.row_action(2, "delete")
        self.app.confirm()

        self.app.wait_notice("Registro eliminado.")
        self.assertEqual([s["id_muestra"] for s in self.server.samples], [1])

    def test_staff_cannot_create_delete_nor_see_modules(self):
        self.enter(STAFF)
        self.open_route("samples")

        self.assertFalse(hasattr(self.app.view, "new_button"))
        self.assertEqual(sorted(self.app.view.table.row_actions[1]), ["edit", "register"])
        self.assertFalse(set(MODULE_KEYS) & set(self.window.shell.items))

    def test_search_and_filters(self):
        self.enter()
        self.open_route("samples")

        self.window.shell.search.insert(0, "escuela")
        self.window.apply_search("escuela")
        self.app.pump()

        self.assertEqual(list(self.app.view.table.row_actions), [2])


class ResultTest(AppTestCase):
    def register(self, values=VALUES):
        self.open_route("samples")
        self.app.row_action(1, "register")
        self.app.wait_view("result_form")
        for name, value in values.items():
            self.app.type(name, value)

    def test_irca_is_the_one_the_server_calculates_while_typing(self):
        self.enter(STAFF)
        self.register()

        self.app.wait(lambda: self.app.view.summary.level_label == "Riesgo alto", "el IRCA")

        expected = self.server.evaluate(VALUES)["irca"]
        self.assertEqual(self.app.view.summary.value.cget("text"), str(expected).replace(".", ","))
        self.assertEqual(self.app.view.summary.verdict, "No apta para consumo")
        self.assertEqual(self.app.view.marks["cloro"].cget("text"), "No cumple")
        self.assertEqual(self.server.count("POST", "/api/resultados"), 0)

    def test_invalid_value_is_explained_and_hides_the_irca(self):
        self.enter()
        self.register({"cloro": "abc"})

        self.app.wait(lambda: "Escriba un número" in self.app.view.marks["cloro"].cget("text"), "el estado")

        self.assertEqual(self.app.view.summary.level_label, "")

    def test_save_edit_report_and_delete(self):
        self.enter(STAFF)
        self.register()
        self.app.click(self.app.view.save_button)
        self.app.wait_view("result")
        self.assertEqual(self.app.view.summary.level_label, "Riesgo alto")

        self.app.click(self.app.view.report_button)
        self.app.wait_notice("Archivo guardado: resultado-1-")
        report = next((self.folder / "descargas").glob("resultado-1-*.pdf"))
        self.assertEqual(report.read_bytes(), ReportServer.PDF)

        self.app.click(self.app.view.edit_button)
        self.app.wait_view("result_form")
        self.app.type("cloro", "1")
        self.app.click(self.app.view.save_button)
        self.app.wait_view("result")
        self.assertEqual(self.payload_of("PUT", "/api/resultados/1")["cloro"], "1")

        self.app.click(self.app.view.delete_button)
        self.app.confirm()

        self.app.wait_view("results")
        self.assertEqual(self.server.results, [])

    def test_missing_report_route_is_explained(self):
        self.server.has_report = False
        self.server.results.append({"id_resultado": 1, "id_muestra": 1, "irca": 0.0, "nivel_riesgo": "sin riesgo",
                                    "resultado": "APTO", "fecha_resultado": "2026-12-30"})
        self.enter()
        self.open_route("results")

        self.app.row_action(1, "report")

        self.app.wait(lambda: self.app.notice, "el aviso")
        self.assertEqual(self.app.notice, "El informe PDF todavía no está disponible en el servidor.")

    def test_export_saves_the_excel(self):
        self.enter(STAFF)
        self.open_route("results")

        self.app.click(self.app.view.export_button)

        self.app.wait_notice("Archivo guardado: Resultados.xlsx.")
        self.assertEqual((self.folder / "descargas" / "Resultados.xlsx").read_bytes(), self.server.excel)


class ModuleTest(AppTestCase):
    def save_record(self, **values):
        for name, value in values.items():
            self.app.type(name, value)
        self.app.click(self.app.view.save_button)

    def create(self, module, **values):
        self.open_module(module)
        self.app.click(self.app.view.new_button)
        self.app.wait_view("record_form")
        for name, caption in values.pop("choices", {}).items():
            self.app.select(name, caption)
        self.save_record(**values)
        self.app.wait_view("records")

    def edit_and_delete(self, key, field, value):
        self.app.row_action(key, "edit")
        self.app.wait_view("record_form")
        self.save_record(**{field: value})
        self.app.wait_view("records")
        self.app.row_action(key, "delete")
        self.app.confirm()
        self.app.wait_notice("Registro eliminado.")

    def test_clients_create_edit_delete(self):
        self.enter()
        self.create("clientes", documento="777", NombreCompleto="PRUEBA Cliente")
        self.assertEqual(len(self.server.clients), 2)

        self.edit_and_delete(2, "NombreCompleto", "PRUEBA Cliente editado")

        self.assertEqual(len(self.server.clients), 1)

    def test_supervisors_create_edit_delete(self):
        self.enter(SECONDARY)
        self.create("encargados", Nombre_completo="PRUEBA Encargada", Correo="e@prueba.test", Telefono="3000000000",
                    choices={"Cargo": "Instructor", "Genero": "Femenino"})

        self.edit_and_delete(1, "Telefono", "3111111111")

        self.assertEqual(self.server.supervisors, [])

    def test_parameters_create_edit_delete_and_protected_ones_stay(self):
        self.enter()
        self.create("parametros", Nom_parametro="PRUEBA Dureza", Unidad_medida="mg/L", metodo="Titulación",
                    minimo="0", maximo="300")
        self.assertEqual(sorted(self.app.view.table.row_actions[8]), ["delete", "edit"])
        self.assertEqual(sorted(self.app.view.table.row_actions[1]), ["edit"])

        self.edit_and_delete(8, "maximo", "250")

        self.app.row_action(1, "edit")
        self.app.wait_view("record_form")
        self.assertEqual(self.app.view.fields["puntaje_irca"].entry.cget("state"), "readonly")

    def test_missing_fields_are_marked_without_calling(self):
        self.enter()
        self.open_module("parametros")
        self.app.click(self.app.view.new_button)
        self.app.wait_view("record_form")

        self.app.click(self.app.view.save_button)

        self.assertIn("Complete", self.app.view.fields["Nom_parametro"].error)
        self.assertEqual(self.server.count("POST", "/api/parametros"), 0)

    def test_server_field_errors_go_to_their_field(self):
        self.server.fail_next[("POST", "/api/clientes")] = (422, {"mensaje": "Revise los datos enviados.",
                                                                  "errores": {"documento": "Ese documento ya existe."}})
        self.enter()
        self.open_module("clientes")
        self.app.click(self.app.view.new_button)
        self.app.wait_view("record_form")

        self.save_record(documento="1020", NombreCompleto="PRUEBA")

        self.app.wait(lambda: self.app.view.fields["documento"].error, "el error")
        self.assertEqual(self.app.notice, "Revise los campos marcados.")

    def test_users_create_disable_and_delete(self):
        self.enter()
        self.create("usuarios", name="PRUEBA Nuevo", email="n@prueba.test", password="clave-larga-1",
                    choices={"Tipo_usuario": "Administrativo"})
        self.assertNotIn(("Activo",), self.app.view.table.get_cell_texts())

        self.app.row_action(4, "toggle")
        self.app.confirm()
        self.app.wait(lambda: self.server.users[-1]["estado"] == 1, "el usuario deshabilitado")
        self.app.wait_notice("Los cambios se guardaron.")
        self.app.row_action(4, "delete")
        self.app.confirm()

        self.app.wait_notice("Registro eliminado.")
        self.assertEqual(len(self.server.users), 3)
        self.assertEqual(sorted(self.app.view.table.row_actions[1]), ["edit"])

    def test_secondary_admin_cannot_touch_the_administrator(self):
        self.enter(SECONDARY)
        self.open_module("usuarios")

        self.assertEqual(sorted(self.app.view.table.row_actions[1]), ["locked"])
        self.app.row_action(1, "locked")

        self.assertEqual(self.app.notice, ADMIN_ONLY)

    def test_editing_own_account_updates_the_top_bar_and_returns_to_the_list(self):
        self.enter()
        self.open_module("usuarios")
        self.app.row_action(1, "edit")
        self.app.wait_view("record_form")

        self.save_record(name="PRUEBA Ana Renombrada")

        self.app.wait_view("records")
        self.assertEqual(self.window.shell.identity[0].cget("text"), "PRUEBA Ana Renombrada")


if __name__ == "__main__":
    unittest.main()
