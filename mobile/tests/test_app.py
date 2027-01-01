"""Pruebas de las piezas de la interfaz y del recorrido completo en una ventana real."""

import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from h2olab.core.errors import ApiError
from h2olab.device import files
from h2olab.ui.navigation import Navigator
from h2olab.ui.tasks import TaskRunner

MOBILE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class TaskRunnerTest(unittest.TestCase):
    def setUp(self):
        self.jobs = []
        self.outcomes = []
        self.runner = TaskRunner(lambda callback: callback(), self.jobs.append)

    def collect(self, result, error):
        self.outcomes.append((result, error))

    def test_second_tap_does_not_repeat_the_request(self):
        self.assertTrue(self.runner.run(lambda: 1, self.collect, "save"))
        self.assertFalse(self.runner.run(lambda: 2, self.collect, "save"))
        self.jobs.pop()()

        self.assertEqual(self.outcomes, [(1, None)])
        self.assertTrue(self.runner.run(lambda: 3, self.collect, "save"))

    def test_api_error_is_delivered(self):
        failure = ApiError("x", 409)

        def work():
            raise failure

        self.runner.run(work, self.collect)
        self.jobs.pop()()

        self.assertIs(self.outcomes[0][1], failure)

    def test_unexpected_error_is_not_shown_raw(self):
        def work():
            raise KeyError("nom_bd")

        self.runner.run(work, self.collect)
        with self.assertLogs("h2olab", "ERROR"):
            self.jobs.pop()()

        self.assertNotIn("nom_bd", self.outcomes[0][1].message)


class NavigatorTest(unittest.TestCase):
    def setUp(self):
        self.navigator = Navigator(lambda route: None)
        self.navigator.reset("home")

    def names(self):
        return [route.name for route in self.navigator.stack]

    def test_back_returns_to_previous_screen_then_home_then_system(self):
        self.navigator.reset("samples")
        self.navigator.open("sample", sample_id=1)

        self.assertTrue(self.navigator.back())
        self.assertTrue(self.navigator.back())
        self.assertEqual(self.names(), ["home"])
        self.assertFalse(self.navigator.back())

    def test_login_back_goes_to_the_system(self):
        self.navigator.reset("login")

        self.assertFalse(self.navigator.back())

    def test_revisiting_a_record_does_not_stack_it_again(self):
        self.navigator.open("result", result_id=4)
        self.navigator.open("sample", sample_id=1)
        self.navigator.open("result", result_id=4)

        self.assertEqual(self.names(), ["home", "result"])

    def test_dropping_a_deleted_record_shows_the_previous_screen(self):
        self.navigator.open("samples")
        self.navigator.open("sample", sample_id=1)
        self.navigator.open("result_form", sample_id=1)

        self.navigator.drop("sample_id", 1)

        self.assertEqual(self.names(), ["home", "samples"])
        self.navigator.reset("sample", sample_id=2)
        self.navigator.drop("sample_id", 2)
        self.assertEqual(self.names(), ["home"])


class ExportTest(unittest.TestCase):
    def test_file_is_written_in_the_export_folder(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch.dict(os.environ, {"H2OLAB_EXPORT_DIR": folder}):
            saved = files.save_export(b"PK", "Resultados.xlsx")

            with open(saved.location, "rb") as handle:
                self.assertEqual(handle.read(), b"PK")
            self.assertIsNone(saved.uri)


class PackagingTest(unittest.TestCase):
    """El APK no lleva acceso a la base de datos ni credenciales."""

    def test_sources_have_no_database_access(self):
        sources = [os.path.join(MOBILE, "buildozer.spec"), os.path.join(MOBILE, "main.py")]
        for folder, _, names in os.walk(os.path.join(MOBILE, "h2olab")):
            sources += [os.path.join(folder, name) for name in names if name.endswith(".py")]
        for path in sources:
            with self.subTest(path=path), open(path, encoding="utf-8") as handle:
                content = handle.read().lower()
                for word in ("pymysql", "bcrypt", "root1234", "3306"):
                    self.assertNotIn(word, content)


class RegressionTest(unittest.TestCase):
    """Casos de la revisión de H4 en una ventana real, con un servidor que responde cuando se le indica."""

    def test_review_cases(self):
        done = subprocess.run([sys.executable, "-m", "tests.regressions"], cwd=MOBILE, capture_output=True,
                              encoding="utf-8", errors="replace", timeout=300,
                              env={**os.environ, "PYTHONIOENCODING": "utf-8"})

        self.assertEqual(done.returncode, 0, (done.stdout + done.stderr)[-3000:])


class OfflineCaseTest(unittest.TestCase):
    """Captura sin conexión en una ventana real: cortes, dos usuarios, sesión vencida y archivo dañado."""

    def test_offline_capture_cases(self):
        done = subprocess.run([sys.executable, "-m", "tests.offline_cases"], cwd=MOBILE, capture_output=True,
                              encoding="utf-8", errors="replace", timeout=300,
                              env={**os.environ, "PYTHONIOENCODING": "utf-8"})

        self.assertEqual(done.returncode, 0, (done.stdout + done.stderr)[-3000:])


class WalkthroughTest(unittest.TestCase):
    """Recorrido con toques en una ventana de 390x844; necesita pantalla."""

    def test_full_walkthrough_in_both_themes(self):
        # Los dos temas van a la vez: cada uno con su ventana, su doble y su carpeta de datos
        with tempfile.TemporaryDirectory() as folder:
            runs = {}
            for theme in ("light", "dark"):
                log = open(os.path.join(folder, f"{theme}.log"), "w+", encoding="utf-8", errors="replace")
                runs[theme] = subprocess.Popen(
                    [sys.executable, "-m", "tests.walkthrough", "--theme", theme], cwd=MOBILE,
                    stdout=log, stderr=subprocess.STDOUT, env={**os.environ, "PYTHONIOENCODING": "utf-8"}), log
            for theme, (process, log) in runs.items():
                with self.subTest(theme=theme), log:
                    code = process.wait(timeout=300)
                    log.seek(0)

                    self.assertEqual(code, 0, log.read()[-3000:])
