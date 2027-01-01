"""Arma la aplicación: servicios, pantallas y ventana."""

import logging

import customtkinter as ctk

from h2olab.core.http import UrllibTransport
from h2olab.core.session import Session
from h2olab.core.settings import Settings
from h2olab.ui.tasks import TaskRunner

from . import paths, theme
from .api import DesktopApi
from .config import ConfigStore, MemoryStore
from .context import AppContext
from .views.auth import LoginView, SettingsView
from .views.home import HomeView
from .views.records import RecordFormView, RecordListView
from .views.result_form import ResultFormView
from .views.results import ResultDetailView, ResultsView
from .views.sample_form import SampleFormView
from .views.samples import SamplesView
from .window import MainThreadQueue, Window

ROUTES = {
    "login": LoginView, "settings": SettingsView, "home": HomeView, "samples": SamplesView,
    "sample_form": SampleFormView, "results": ResultsView, "result": ResultDetailView,
    "result_form": ResultFormView, "records": RecordListView, "record_form": RecordFormView,
}


def configure_logging():
    """El detalle de los fallos va a un archivo; nunca se muestra en pantalla."""
    data_dir = paths.get_data_dir()
    try:
        data_dir.mkdir(parents=True, exist_ok=True)
        handler = logging.FileHandler(data_dir / "h2olab.log", encoding="utf-8")
    except OSError:
        handler = logging.NullHandler()
    logging.basicConfig(level=logging.WARNING, handlers=[handler],
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s")


def build_window(transport=None, execute=None):
    """transport y execute permiten probar la app sin red ni hilos."""
    theme.load_resources()
    ctk.set_default_color_theme("blue")
    settings = Settings(ConfigStore(paths.get_config_path(), paths.get_data_dir() / "preferences.json"))
    session = Session(MemoryStore())
    jobs = MainThreadQueue()
    tasks = TaskRunner(jobs.post, execute) if execute else TaskRunner(jobs.post)
    api = DesktopApi(transport or UrllibTransport(), settings, session)
    return Window(AppContext(api, session, settings, tasks), jobs, ROUTES)
