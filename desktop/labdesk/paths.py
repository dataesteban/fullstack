"""Dónde están los recursos, la configuración y los datos de la app."""

import os
import sys
from pathlib import Path

_FROZEN = getattr(sys, "frozen", False)
_SOURCE_DIR = Path(__file__).resolve().parents[1]
# Con PyInstaller los recursos se descomprimen en una carpeta temporal y config.ini va junto al .exe
RESOURCE_DIR = Path(getattr(sys, "_MEIPASS", _SOURCE_DIR))
APP_DIR = Path(sys.executable).resolve().parent if _FROZEN else _SOURCE_DIR
ASSETS_DIR = RESOURCE_DIR / "assets"


def get_config_path():
    return Path(os.environ.get("H2OLAB_CONFIG") or APP_DIR / "config.ini")


def get_data_dir():
    """Preferencias y registro de fallos, en el perfil de quien usa el equipo."""
    default = Path(os.environ.get("APPDATA") or Path.home()) / "H2OLab"
    return Path(os.environ.get("H2OLAB_DATA_DIR") or default)


def get_download_dir():
    return Path(os.environ.get("H2OLAB_EXPORT_DIR") or Path.home() / "Downloads")
