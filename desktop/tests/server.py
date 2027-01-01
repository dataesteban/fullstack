"""Servidor real de pruebas: base temporal h2o-lab-escritorio y `php -S` en un puerto propio.

    python -m tests.server preparar            # recrea la base con tres usuarios PRUEBA
    python -m tests.server borrar              # elimina la base temporal
"""

import os
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import bcrypt

FULLSTACK = Path(__file__).resolve().parents[2]
ROOT = FULLSTACK.parent
DATABASE = "h2o-lab-escritorio"
PASSWORD = "PRUEBA-clave-2026"
USERS = (("PRUEBA Administradora", "prueba.admin@h2olab.test", 0),
         ("PRUEBA Secundario", "prueba.secundario@h2olab.test", 1),
         ("PRUEBA Administrativo", "prueba.operario@h2olab.test", 2))
_MYSQL = r"C:\Program Files\MySQL\MySQL Workbench 8.0 CE\mysql.exe"
_PHP = shutil.which("php") or str(ROOT / "php" / "php.exe")


def _read_env_password():
    for line in (FULLSTACK / ".env").read_text(encoding="utf-8").splitlines():
        if line.startswith("DB_PASSWORD="):
            return line.split("=", 1)[1].strip().strip('"')
    return ""


def run_sql(statement, database=None):
    command = [_MYSQL, "-uroot", "--default-character-set=utf8mb4", "-N", "-e", statement]
    if database:
        command.append(database)
    environment = dict(os.environ, MYSQL_PWD=_read_env_password())
    return subprocess.run(command, env=environment, check=True, capture_output=True, text=True,
                          encoding="utf-8").stdout


def _build_environment(**overrides):
    # Sin caché en disco no hay límite de peticiones y no se toca el almacenamiento de la app real
    return dict(os.environ, DB_DATABASE=DATABASE, CACHE_DRIVER="array", SESSION_DRIVER="array",
                APP_DEBUG="false", MAIL_MAILER="log", **overrides)


def prepare_database():
    drop_database()
    bash = shutil.which("bash") or r"C:\Program Files\Git\bin\bash.exe"
    subprocess.run([bash, "tools/respaldo.sh", "cargar", "fullstack/database/schema.sql", DATABASE], cwd=ROOT,
                   check=True, capture_output=True)
    subprocess.run([_PHP, "artisan", "migrate", "--force"], cwd=FULLSTACK, env=_build_environment(), check=True,
                   capture_output=True)
    hashed = bcrypt.hashpw(PASSWORD.encode(), bcrypt.gensalt(8)).decode().replace("$2b$", "$2y$")
    values = ",".join(f"('{name}','{email}','{hashed}',{role},0,NOW())" for name, email, role in USERS)
    run_sql(f"INSERT INTO users (name,email,password,Tipo_usuario,estado,created_at) VALUES {values}", DATABASE)


def drop_database():
    run_sql(f"DROP DATABASE IF EXISTS `{DATABASE}`")


class PhpServer:
    def __init__(self, port, **environment):
        self.url = f"http://127.0.0.1:{port}"
        self._command = [_PHP, "-S", f"127.0.0.1:{port}", "-t", "public", "server.php"]
        self._environment = _build_environment(**environment)
        self._process = None

    def __enter__(self):
        self._process = subprocess.Popen(self._command, cwd=FULLSTACK, env=self._environment,
                                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        deadline = time.monotonic() + 20
        while time.monotonic() < deadline:
            try:
                urllib.request.urlopen(self.url + "/estado", timeout=5).close()
                return self
            except OSError:
                time.sleep(0.2)
        self.__exit__(None, None, None)
        raise RuntimeError(f"El servidor no respondió en {self.url}")

    def __exit__(self, *_error):
        if self._process:
            self._process.terminate()
            self._process.wait(timeout=10)
            self._process = None


if __name__ == "__main__":
    {"preparar": prepare_database, "borrar": drop_database}[sys.argv[1]]()
