"""Piezas sin ventana: fechas, archivos, configuración, informe y lo que no debe empaquetarse."""

import configparser
import json
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest import mock

from tests import load_fake_api
from tests.driver import DESKTOP

from h2olab.core.errors import ApiError
from h2olab.core.session import Session
from h2olab.core.settings import DEFAULT_SERVER, Settings
from labdesk import dates, files
from labdesk.api import REPORT_UNAVAILABLE, DesktopApi
from labdesk.config import ConfigStore, MemoryStore, parse_server_url

fakes = load_fake_api()


class DatesTest(unittest.TestCase):
    def test_reads_day_month_year(self):
        self.assertEqual(dates.parse_date(" 5/1/2026 "), "2026-01-05")

    def test_rejects_impossible_or_iso_dates(self):
        for text in ("31/02/2026", "2026-01-05", "", "1/1/26", "01/01/0001"):
            with self.subTest(text=text):
                self.assertIsNone(dates.parse_date(text))

    def test_reads_only_real_times(self):
        self.assertEqual(dates.parse_time("8:05"), "08:05")
        self.assertIsNone(dates.parse_time("24:00"))
        self.assertIsNone(dates.parse_time("8"))


class FilesTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def test_report_name_matches_the_web(self):
        name = files.build_report_name(36, datetime(2026, 12, 31, 16, 11))

        self.assertEqual(name, "resultado-36-20261231-1611.pdf")

    def test_never_replaces_a_previous_file(self):
        first = files.save_download(b"uno", "Resultados.xlsx", self.folder)
        second = files.save_download(b"dos", "Resultados.xlsx", self.folder)

        self.assertEqual(second.name, "Resultados (2).xlsx")
        self.assertEqual(first.read_bytes(), b"uno")

    def test_file_without_viewer_is_reported_not_raised(self):
        no_viewer = mock.patch("os.startfile", side_effect=OSError, create=True)
        with no_viewer, mock.patch.dict("os.environ", {}, clear=True):
            self.assertFalse(files.open_file(self.folder / "x.pdf"))


class ConfigStoreTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.config = Path(folder.name) / "config.ini"
        self.preferences = Path(folder.name) / "preferences.json"

    def build_settings(self):
        return Settings(ConfigStore(self.config, self.preferences))

    def test_without_file_uses_local_server(self):
        self.assertEqual(self.build_settings().server_url, DEFAULT_SERVER)

    def test_reads_address_written_with_notepad(self):
        self.config.write_text("[server]\nurl = http://10.0.0.5:8000\n", encoding="utf-8-sig")

        self.assertEqual(self.build_settings().server_url, "http://10.0.0.5:8000")

    def test_unreadable_file_does_not_stop_the_app(self):
        self.config.write_text("sin sección", encoding="utf-8")

        with self.assertLogs("h2olab", "WARNING"):
            self.assertEqual(self.build_settings().server_url, DEFAULT_SERVER)

    def test_config_holds_only_the_address(self):
        settings = self.build_settings()

        settings.save_theme("dark")
        settings.save_server_url("192.168.1.20")

        parser = configparser.ConfigParser(interpolation=None)
        parser.read(self.config, encoding="utf-8")
        self.assertEqual(dict(parser["server"]), {"url": "http://192.168.1.20:8000"})
        self.assertEqual(parser.sections(), ["server"])
        self.assertEqual(json.loads(self.preferences.read_text(encoding="utf-8")), {"theme": "dark"})
        self.assertEqual(self.build_settings().theme, "dark")

    def test_example_points_to_local_server(self):
        store = ConfigStore(DESKTOP / "config.example.ini", self.preferences)

        self.assertEqual(Settings(store).server_url, DEFAULT_SERVER)

    def test_session_is_not_written_to_disk(self):
        session = Session(MemoryStore())

        session.open("token", {"id": 1, "name": "PRUEBA", "Tipo_usuario": 0})
        session.close()

        self.assertFalse(session.is_open)


class ServerAddressTest(unittest.TestCase):
    def test_completes_a_bare_ip(self):
        self.assertEqual(parse_server_url("192.168.1.20"), "http://192.168.1.20:8000")

    def test_scheme_without_a_server_is_not_an_address(self):
        for text in ("http://", "https://", "http:", "http:///", "http://:8000", "[", "ftp://equipo"):
            with self.subTest(text=text):
                self.assertIsNone(parse_server_url(text))


class ReportTest(unittest.TestCase):
    class Transport:
        def __init__(self, *answers):
            self.answers = list(answers)

        def send(self, method, url, headers, body=None):
            return self.answers.pop(0)

    def fetch(self, *answers):
        session = Session(MemoryStore())
        return DesktopApi(self.Transport(*answers), Settings(MemoryStore()), session).get_report(7)

    def test_returns_the_pdf(self):
        self.assertEqual(self.fetch((200, b"%PDF-1.7 x")), b"%PDF-1.7 x")

    def test_missing_route_is_explained(self):
        result = (200, json.dumps({"data": {"id_resultado": 7}}).encode())

        with self.assertRaisesRegex(ApiError, REPORT_UNAVAILABLE):
            self.fetch((404, b"{}"), result)

    def test_deleted_result_says_so(self):
        gone = (404, json.dumps({"mensaje": "El registro no existe."}).encode())

        with self.assertRaisesRegex(ApiError, "El registro no existe."):
            self.fetch(gone, gone)

    def test_rejects_an_answer_that_is_not_a_pdf(self):
        for status, body in ((200, b"<html>"), (500, b""), (401, b"")):
            with self.subTest(status=status), self.assertRaises(ApiError) as caught:
                self.fetch((status, body))
            self.assertEqual(caught.exception.status, None if status == 200 else status)

    def test_server_reason_and_support_code_are_kept(self):
        body = json.dumps({"mensaje": "Algo falló.", "idError": "c3d4"}).encode()

        with self.assertRaises(ApiError) as caught:
            self.fetch((500, body))

        self.assertEqual(caught.exception.support_id, "c3d4")


class PackagingTest(unittest.TestCase):
    def test_app_has_no_database_access_nor_credentials(self):
        sources = [DESKTOP / "app.py", DESKTOP / "H2OLab.spec", *(DESKTOP / "labdesk").rglob("*.py")]

        for source in sources:
            text = source.read_text(encoding="utf-8").lower()
            for word in ("import pymysql", "import bcrypt", "db_password", "3306"):
                with self.subTest(source=source.name, word=word):
                    self.assertNotIn(word, text)


if __name__ == "__main__":
    unittest.main()
