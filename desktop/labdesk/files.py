"""Guarda lo descargado en Descargas y lo abre con el programa del equipo."""

import os
from datetime import datetime

from .paths import get_download_dir

_MAX_COPIES = 50


def build_report_name(result_id, moment=None):
    """El mismo nombre que da la web: resultado-<id>-<AAAAMMDD>-<HHMM>.pdf"""
    return f"resultado-{int(result_id)}-{(moment or datetime.now()):%Y%m%d-%H%M}.pdf"


def save_download(content, filename, folder=None):
    """Ruta donde quedó. No reemplaza un archivo anterior: puede estar abierto en Excel."""
    folder = folder or get_download_dir()
    folder.mkdir(parents=True, exist_ok=True)
    stem, _, extension = filename.rpartition(".")
    for copy in range(1, _MAX_COPIES + 1):
        path = folder / (filename if copy == 1 else f"{stem} ({copy}).{extension}")
        try:
            with open(path, "xb") as handle:
                handle.write(content)
            return path
        except FileExistsError:
            continue
    raise FileExistsError(filename)


def open_file(path):
    """False si el equipo no tiene con qué abrirlo; el archivo ya está guardado."""
    if os.environ.get("H2OLAB_NO_OPEN"):
        return True
    try:
        os.startfile(path)  # noqa: S606 - ruta propia, recién escrita por la app
    except OSError:
        return False
    return True
