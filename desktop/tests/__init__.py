"""Pruebas del escritorio."""

import importlib.util
import sys

from .driver import DESKTOP


def load_fake_api():
    """El doble de la API es el del móvil: un solo contrato simulado para los dos clientes."""
    name = "mobile_fakes"
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, DESKTOP.parent / "mobile" / "tests" / "fakes.py")
        sys.modules[name] = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(sys.modules[name])
    return sys.modules[name]
