"""Arranque de la app: arma las dependencias y atiende el botón atrás."""

import os

from kivy.clock import Clock
from kivy.core.window import Window
from kivy.uix.modalview import ModalView
from kivymd.app import MDApp

from ..core.api import LabApi
from ..core.http import UrllibTransport
from ..core.session import Session
from ..core.settings import Settings
from ..core.storage import JsonFile
from ..device.location import GpsLocator
from ..offline.catalog import PlaceCatalog
from ..offline.store import QueueStore
from .context import AppContext
from .navigation import Navigator
from .place_sync import PlaceSync
from .queue_service import QueueService
from .shell import Shell
from .tasks import TaskRunner

BACK_KEY = 27
DATA_DIR_VARIABLE = "H2OLAB_DATA_DIR"


def post_to_ui(callback):
    Clock.schedule_once(lambda _dt: callback())


def build_context(data_dir, transport=None, tasks=None, locator=None):
    """Conecta las piezas; las pruebas pasan dobles de la red, las tareas y el GPS."""
    session = Session(JsonFile(os.path.join(data_dir, "session.json")))
    settings = Settings(JsonFile(os.path.join(data_dir, "settings.json")))
    transport = transport or UrllibTransport()
    api = LabApi(transport, settings, session)
    ctx = AppContext(api, session, settings, tasks or TaskRunner(post_to_ui), locator or GpsLocator())
    ctx.queue = QueueService(ctx, QueueStore(os.path.join(data_dir, "pending")), transport)
    ctx.places = PlaceCatalog(JsonFile(os.path.join(data_dir, "places.json")), settings)
    ctx.place_sync = PlaceSync(ctx, ctx.places)
    return ctx


class H2OLabApp(MDApp):
    title = "H2O-LAB"

    def __init__(self, ctx=None, **kwargs):
        super().__init__(**kwargs)
        self.ctx = ctx

    def build(self):
        if self.ctx is None:
            self.ctx = build_context(os.environ.get(DATA_DIR_VARIABLE) or self.user_data_dir)
        ctx = self.ctx
        ctx.app_theme = self.theme_cls
        self.theme_cls.primary_palette = "Blue"
        shell = Shell(ctx)
        ctx.shell, ctx.notifier = shell, shell.notifier
        ctx.nav = Navigator(shell.show)
        # El teclado en pantalla no tapa el campo que se está escribiendo
        Window.softinput_mode = "below_target"
        Window.bind(on_keyboard=self._on_key)
        shell.apply_theme(ctx.settings.theme)
        return shell

    def on_start(self):
        # Se dibuja cuando la ventana ya tiene su tamaño
        Clock.schedule_once(lambda _dt: self.open_first_screen())

    def open_first_screen(self):
        ctx = self.ctx
        ctx.nav.reset("home" if ctx.session.is_open else "login")
        # Trae el rol vigente; un token vencido o un usuario deshabilitado devuelven al ingreso
        ctx.refresh_profile()
        if ctx.session.is_open:
            ctx.sync()

    def on_pause(self):
        return True

    def on_resume(self):
        self.ctx.refresh_profile()
        self.ctx.shell.screen.on_resume()
        if self.ctx.session.is_open:
            self.ctx.sync()

    def _on_key(self, _window, key, *_args):
        if key != BACK_KEY:
            return False
        # Una ventana emergente abierta atiende el atrás primero
        if any(isinstance(child, ModalView) for child in Window.children):
            return False
        return self.ctx.shell.go_back()
