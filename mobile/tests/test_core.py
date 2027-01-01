"""Pruebas de las reglas y del cliente de la API, sin Kivy."""

import os
import socket
import tempfile
import unittest
from datetime import datetime

from h2olab.core import modules, notices, roles, samples
from h2olab.core.api import LabApi
from h2olab.core.errors import ApiError, ConnectionFailed, ResponseTimeout
from h2olab.core.formats import format_date, format_number, parse_number
from h2olab.core.http import UrllibTransport
from h2olab.core.results import build_payload, describe_level, describe_limit, locate_on_scale
from h2olab.core.session import Session
from h2olab.core.settings import Settings, normalize_server_url
from h2olab.core.storage import JsonFile
from tests.fakes import PASSWORD, FakeServer, MemoryStore

ADMIN = {"id": 1, "Tipo_usuario": 0}
SECONDARY = {"id": 2, "Tipo_usuario": 1}
STAFF = {"id": 3, "Tipo_usuario": "2"}
NOW = datetime(2026, 12, 31, 7, 5)


def build_api(server):
    session = Session(MemoryStore())
    api = LabApi(server, Settings(MemoryStore()), session)
    return api, session


def build_complete_draft():
    draft = samples.SampleDraft.create_new((1, 1), NOW)
    for name, value in (("documento", "1020"), ("punto_muestreo", "PRUEBA Grifo"), ("direccion", "PRUEBA Calle"),
                        ("latitud", "4.8"), ("longitud", "-74"), ("altitud", "2600")):
        draft.set_value(name, value)
    draft.set_client("1020", "PRUEBA Acueducto El Roble")
    return draft


class ApiTest(unittest.TestCase):
    def setUp(self):
        self.server = FakeServer()
        self.api, self.session = build_api(self.server)

    def log_in(self, email="admin@prueba.test"):
        data = self.api.log_in(email, PASSWORD)
        self.session.open(data["token"], data["usuario"])

    def test_token_travels_after_login(self):
        self.log_in()

        self.assertEqual(self.api.get_profile()["email"], "admin@prueba.test")

    def test_request_without_session_raises_401(self):
        with self.assertRaises(ApiError) as raised:
            self.api.list_samples()

        self.assertEqual(raised.exception.status, 401)

    def test_error_body_keeps_fields_and_support_code(self):
        self.log_in()
        self.server.fail_next[("POST", "/api/clientes")] = (422, {
            "mensaje": "Revise los datos enviados.", "errores": {"documento": "Ya existe."}, "idError": "ff00"})

        with self.assertRaises(ApiError) as raised:
            self.api.save_record("clientes", {})

        self.assertEqual(raised.exception.fields, {"documento": "Ya existe."})
        self.assertEqual(raised.exception.support_id, "ff00")

    def test_unreadable_error_body_hides_technical_detail(self):
        self.log_in()
        self.server.send = lambda *_: (500, b"<html>Stack trace SQLSTATE</html>")

        with self.assertRaises(ApiError) as raised:
            self.api.list_samples()

        self.assertNotIn("SQLSTATE", raised.exception.message)

    def test_unreadable_success_body_is_an_error(self):
        self.server.send = lambda *_: (200, b"<html></html>")

        with self.assertRaises(ApiError):
            self.api.list_samples()

    def test_unknown_document_is_a_new_client(self):
        self.log_in()

        self.assertIsNone(self.api.find_client_name("999"))
        self.assertEqual(self.api.find_client_name("1020"), "PRUEBA Acueducto El Roble")

    def test_preview_missing_in_server_returns_none(self):
        self.server.with_preview = False
        self.log_in()

        self.assertIsNone(self.api.preview_irca({"cloro": "1"}))

    def test_export_returns_the_file_bytes(self):
        self.log_in()

        self.assertEqual(self.api.export_results(), self.server.excel)

    def test_export_of_something_that_is_not_excel_is_an_error(self):
        self.log_in()
        self.server.excel = b"<html><body>Inicie sesion en la red</body></html>"

        with self.assertRaises(ApiError) as raised:
            self.api.export_results()

        self.assertEqual(notices.describe_error(raised.exception).kind, notices.RULE)

    def test_server_check_requires_no_content(self):
        self.api.check_server("http://laboratorio")
        self.server.send = lambda *_: (200, b"<html></html>")

        with self.assertRaises(ApiError):
            self.api.check_server("http://laboratorio")

    def test_token_can_be_revoked_in_a_previous_server(self):
        self.log_in()

        self.api.log_out(self.session.token, "http://anterior:8000")

        self.assertEqual(self.server.urls[-1], ("DELETE", "http://anterior:8000/api/sesion"))

    def test_retry_after_timeout_does_not_duplicate_the_sample(self):
        self.log_in()
        draft = build_complete_draft()
        before = len(self.server.samples)
        self.server.slow_next.add(("POST", "/api/muestras"))

        with self.assertRaises(ResponseTimeout) as raised:
            self.api.save_sample(draft.build_payload(), None, draft.send_key)
        saved = self.api.save_sample(draft.build_payload(), None, draft.send_key)

        self.assertIn("no se duplicará", raised.exception.message)
        self.assertEqual((len(self.server.samples), saved["id_muestra"]), (before + 1, before + 1))

    def test_timeout_after_sending_is_told_apart_from_no_connection(self):
        with socket.socket() as silent:
            silent.bind(("127.0.0.1", 0))
            silent.listen()
            url = f"http://127.0.0.1:{silent.getsockname()[1]}/estado"

            with self.assertRaises(ResponseTimeout):
                UrllibTransport(timeout=0.3).send("GET", url, {})

    def test_delete_sample_with_results_reports_the_reason(self):
        self.log_in()
        self.server.results.append({"id_resultado": 1, "id_muestra": 1})

        with self.assertRaises(ApiError) as raised:
            self.api.delete_sample(1)

        self.assertEqual(raised.exception.status, 409)

    def test_server_off_raises_connection_failed(self):
        with self.assertRaises(ConnectionFailed):
            UrllibTransport(timeout=1).send("GET", "http://127.0.0.1:1/estado", {})

    def test_invalid_address_raises_connection_failed(self):
        with self.assertRaises(ConnectionFailed):
            UrllibTransport(timeout=1).send("GET", "http://[mal/estado", {})


class StorageTest(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.path = os.path.join(self.folder.name, "datos", "session.json")

    def test_session_survives_restart_and_is_erased_on_close(self):
        Session(JsonFile(self.path)).open("abc", {"id": 1, "name": "PRUEBA", "Tipo_usuario": 0, "password": "x"})
        reopened = Session(JsonFile(self.path))

        self.assertTrue(reopened.is_open)
        self.assertNotIn("password", reopened.user)
        reopened.close()
        self.assertFalse(os.path.exists(self.path))
        reopened.close()

    def test_damaged_file_reads_as_empty(self):
        os.makedirs(os.path.dirname(self.path))
        with open(self.path, "w", encoding="utf-8") as handle:
            handle.write("[1,")

        self.assertEqual(JsonFile(self.path).read(), {})


class SettingsTest(unittest.TestCase):
    def test_server_url_is_completed(self):
        cases = {
            "": "http://127.0.0.1:8000", "192.168.1.20": "http://192.168.1.20:8000",
            "192.168.1.20:9000/": "http://192.168.1.20:9000", "https://lab.test": "https://lab.test",
        }
        for written, expected in cases.items():
            with self.subTest(written=written):
                self.assertEqual(normalize_server_url(written), expected)

    def test_preferences_are_saved(self):
        store = MemoryStore()
        settings = Settings(store)
        settings.save_theme("dark")
        settings.save_last_place(1, 2)
        settings.save_server_url("10.0.0.5")

        reloaded = Settings(store)

        self.assertEqual((reloaded.theme, reloaded.last_place, reloaded.server_url),
                         ("dark", (1, 2), "http://10.0.0.5:8000"))


class RolesTest(unittest.TestCase):
    def test_only_admins_create_samples_and_manage_modules(self):
        self.assertEqual([roles.is_admin(u) for u in (ADMIN, SECONDARY, STAFF)], [True, True, False])

    def test_secondary_admin_cannot_touch_administrators(self):
        self.assertFalse(roles.can_manage_account(SECONDARY, ADMIN))
        self.assertTrue(roles.can_manage_account(SECONDARY, STAFF))
        self.assertEqual([r for r, _ in roles.list_assignable_roles(SECONDARY)], [1, 2])

    def test_nobody_disables_or_deletes_own_account(self):
        self.assertFalse(roles.can_disable_or_delete(ADMIN, ADMIN))
        self.assertTrue(roles.can_disable_or_delete(ADMIN, SECONDARY))


class NoticeTest(unittest.TestCase):
    def test_each_status_maps_to_its_kind_and_text(self):
        cases = [
            (ConnectionFailed(), notices.OFFLINE, "No hay conexión con el servidor."),
            (ApiError("x", 401), notices.SESSION, notices.SESSION_ENDED),
            (ApiError("Motivo claro.", 409), notices.RULE, "Motivo claro."),
            (ApiError("Espere.", 429), notices.RULE, "Espere."),
            (ApiError("SQL", 500, support_id="a1"), notices.SERVER,
             "Tuvimos un problema. Intente de nuevo. Código de soporte: a1."),
            (ApiError("Registre un parámetro.", 422), notices.VALIDATION, "Registre un parámetro."),
        ]
        for error, kind, message in cases:
            with self.subTest(status=error.status):
                self.assertEqual(notices.describe_error(error), notices.Notice(kind, message))

    def test_field_errors_without_field_on_screen_are_spelled_out(self):
        error = ApiError("Revise.", 422, {"id_muestra": "La muestra no existe."})

        self.assertEqual(notices.describe_error(error).message, "La muestra no existe.")
        self.assertEqual(notices.describe_error(error, ("id_muestra",)).message, notices.CHECK_FIELDS)


class SampleTest(unittest.TestCase):
    def test_overview_keeps_the_latest_result(self):
        overview = samples.build_overview(
            [{"id_muestra": 1}, {"id_muestra": 2}],
            [{"id_muestra": 1, "id_resultado": 9, "resultado": "NO APTO"},
             {"id_muestra": 1, "id_resultado": 3, "resultado": "APTO"}])

        self.assertEqual(overview[0]["result"]["id_resultado"], 9)
        self.assertIsNone(overview[1]["result"])

    def test_filters_by_state_and_text_without_accents(self):
        overview = [
            {"id_muestra": 1, "punto_muestreo": "Cañería", "result": None},
            {"id_muestra": 2, "punto_muestreo": "Río", "result": {"resultado": "NO APTO"}},
        ]

        self.assertEqual(len(samples.filter_samples(overview, samples.FILTER_PENDING)), 1)
        self.assertEqual(samples.filter_samples(overview, samples.FILTER_UNSUITABLE)[0]["id_muestra"], 2)
        self.assertEqual(samples.filter_samples(overview, search="rio")[0]["id_muestra"], 2)

    def test_new_draft_has_type_time_and_last_place(self):
        draft = samples.SampleDraft.create_new((1, 4), NOW)

        self.assertEqual(
            (draft.data["tipo_muestra"], draft.data["hora_muestreo"], draft.data["fecha_rrecepcion"],
             draft.data["id_municipio"]),
            ("Simple", "07:05", "2026-12-31", 4))

    def test_resumed_draft_updates_the_time_nobody_changed(self):
        draft = samples.SampleDraft.create_new(now=NOW)
        draft.set_value("hora_muestreo", "06:30")

        draft.refresh_moment(datetime(2027, 1, 1, 15, 40))

        self.assertEqual((draft.data["hora_muestreo"], draft.data["hora_rrecepcion"], draft.data["fecha_muestreo"]),
                         ("06:30", "15:40", "2027-01-01"))

    def test_sent_draft_keeps_its_time_and_key(self):
        draft = samples.SampleDraft.create_new(now=NOW)
        key = draft.send_key
        draft.freeze_moment()

        draft.refresh_moment(datetime(2027, 1, 1, 15, 40))

        self.assertEqual((draft.data["hora_muestreo"], draft.send_key), ("07:05", key))
        self.assertNotEqual(samples.SampleDraft.create_new().send_key, key)

    def test_new_client_requires_a_name(self):
        draft = samples.SampleDraft.create_new(now=NOW)
        draft.set_value("documento", "55")
        draft.set_value("punto_muestreo", "Grifo")
        draft.set_client("55", None)

        self.assertEqual(list(draft.validate_step(samples.STEP_CLIENT)), ["NombreCompleto"])
        draft.set_value("NombreCompleto", " PRUEBA Nuevo ")
        self.assertEqual(draft.validate_step(samples.STEP_CLIENT), {})
        self.assertEqual(draft.build_payload()["NombreCompleto"], "PRUEBA Nuevo")

    def test_changing_document_forgets_the_lookup(self):
        draft = samples.SampleDraft.create_new(now=NOW)
        draft.set_value("documento", "55")
        draft.set_client("55", "PRUEBA")
        draft.set_value("documento", "56")
        draft.set_client("55", "PRUEBA tarde")

        self.assertIsNone(draft.client_name)
        self.assertFalse(draft.is_new_client)

    def test_document_must_be_a_number_in_range(self):
        for written in ("12.3", "abc", "0", "99999999999"):
            with self.subTest(written=written):
                draft = samples.SampleDraft.create_new(now=NOW)
                draft.set_value("documento", written)
                self.assertIn("documento", draft.validate_step(samples.STEP_CLIENT))

    def test_department_change_clears_municipality(self):
        draft = samples.SampleDraft.create_new((1, 4), NOW)

        draft.set_value("id_departamento", 2)

        self.assertIsNone(draft.data["id_municipio"])
        self.assertIn("id_municipio", draft.validate_step(samples.STEP_PLACE))

    def test_editing_sends_the_whole_sample_with_optional_fields(self):
        sample = FakeServer().samples[0]
        sample.update(Observaciones="Lluvia", NombreCompleto="PRUEBA")

        payload = samples.SampleDraft.create_from_sample(sample).build_payload()

        self.assertEqual((payload["Observaciones"], payload["hora_muestreo"]), ("Lluvia", "08:10"))
        self.assertNotIn("NombreCompleto", payload)

    def test_server_field_leads_to_its_step(self):
        self.assertEqual([samples.find_step(f) for f in ("documento", "latitud", "Caudal", "otro")], [0, 1, 2, 2])


class ResultTest(unittest.TestCase):
    PH = {"nom_bd": "ph", "minimo": "6.5", "maximo": "9,0", "Unidad_medida": "PH"}

    def test_limits_read_like_the_web(self):
        self.assertEqual(describe_limit(self.PH), "6,5 a 9")
        self.assertEqual(describe_limit({"minimo": "0", "maximo": "2", "Unidad_medida": "UNT"}), "hasta 2 UNT")
        self.assertEqual(describe_limit({"minimo": "0", "maximo": "0", "Unidad_medida": "UFC"}), "0 UFC")
        self.assertEqual(describe_limit({"minimo": "x"}), "Sin límite válido")

    def test_scale_mark_stays_inside(self):
        self.assertEqual(locate_on_scale(self.PH, "99")[2], 1.0)
        self.assertIsNone(locate_on_scale(self.PH, "")[2])
        self.assertIsNone(locate_on_scale({"minimo": ""}, "1"))

    def test_levels(self):
        self.assertEqual(describe_level(None).label, "Pendiente")
        self.assertEqual(describe_level({"nivel_riesgo": "sin calcular"}).label, "Sin calcular")
        self.assertEqual(describe_level({"nivel_riesgo": "alto"}).key, "high")

    def test_payload_keeps_empty_values_to_erase_them(self):
        payload = build_payload({"cloro": " 1,2 ", "color": ""}, "2026-12-31", 7)

        self.assertEqual(payload, {"cloro": "1,2", "color": "", "fecha_resultado": "2026-12-31", "id_muestra": 7})

    def test_number_formats(self):
        self.assertEqual((format_number("7.50"), format_date("2026-12-31"), parse_number("nan")),
                         ("7,5", "31/12/2026", None))


class ModuleTest(unittest.TestCase):
    def test_password_is_required_only_for_new_users(self):
        new = {f.name: f for f in modules.list_form_fields(modules.USERS, ADMIN)}
        edit = {f.name: f for f in modules.list_form_fields(modules.USERS, SECONDARY, {"id": 3})}

        self.assertTrue(new["password"].required)
        self.assertFalse(edit["password"].required)
        self.assertEqual(len(edit["Tipo_usuario"].options), 2)

    def test_payload_omits_empty_password(self):
        fields = modules.list_form_fields(modules.USERS, ADMIN, {"id": 3})

        payload = modules.build_payload(fields, {"name": " A ", "email": "a@b.co", "password": "", "Tipo_usuario": 0})

        self.assertEqual(payload, {"name": "A", "email": "a@b.co", "Tipo_usuario": 0})

    def test_missing_required_fields(self):
        missing = modules.find_missing(modules.CLIENTS.fields, {"documento": "1"})

        self.assertEqual(list(missing), ["NombreCompleto"])

    def test_resolution_parameters_are_protected(self):
        self.assertTrue(modules.is_protected_parameter(modules.PARAMETERS, {"puntaje_irca": 15}))
        self.assertFalse(modules.is_protected_parameter(modules.PARAMETERS, {"puntaje_irca": None}))
        self.assertFalse(modules.is_protected_parameter(modules.CLIENTS, {"puntaje_irca": 15}))


if __name__ == "__main__":
    unittest.main()
