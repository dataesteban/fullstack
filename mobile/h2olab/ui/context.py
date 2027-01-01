"""Servicios que comparten las pantallas."""

from ..core import notices, roles
from ..core.errors import ResponseTimeout
from .navigation import FORMS, requires_admin
from .outbox import Outbox

FORBIDDEN = 403


class AppContext:
    def __init__(self, api, session, settings, tasks, locator):
        self.api = api
        self.session = session
        self.settings = settings
        self.tasks = tasks
        self.locator = locator
        # Los pone la app al construir la interfaz
        self.nav = None
        self.shell = None
        self.notifier = None
        self.sample_draft = None
        self.outbox = Outbox(self)
        # Los pone build_context: envío de lo guardado y listas para trabajar sin señal
        self.queue = None
        self.places = None
        self.place_sync = None

    @property
    def user(self):
        return self.session.user

    def report_error(self, error, shown_fields=()):
        """Avisa el error; con la sesión vencida vuelve al ingreso y ante un 403 revisa el rol."""
        notice = notices.describe_error(error, shown_fields)
        # Un servidor lento sí está conectado: no se pone la franja de sin conexión
        if notice.kind == notices.OFFLINE and not isinstance(error, ResponseTimeout):
            self.shell.set_online(False)
        if notice.kind == notices.SESSION and self.session.is_open:
            self.end_session()
        self.notifier.show(notice)
        if error.status == FORBIDDEN:
            self.refresh_profile()

    def refresh_profile(self):
        """Trae el perfil del servidor: el rol pudo cambiar mientras la sesión estaba guardada."""
        if not self.session.is_open:
            return
        generation = self.session.generation

        def done(profile, error):
            if generation != self.session.generation:
                return
            if error is None:
                self.apply_profile(profile)
            elif error.status == 401:
                self.report_error(error)

        self.tasks.run(self.api.get_profile, done)

    def apply_profile(self, profile):
        """Guarda los datos nuevos y redibuja el menú y los botones según el rol."""
        previous = dict(self.session.user)
        self.session.update_user(profile)
        if self.session.user == previous:
            return
        if not roles.is_admin(self.user):
            self.sample_draft = None
        if not roles.is_admin(self.user) and any(map(requires_admin, self.nav.stack)):
            self.nav.reset("home")
        elif self.nav.current.name not in FORMS:
            # Un formulario abierto no se redibuja: se perdería lo escrito
            self.nav.refresh()
        if roles.get_role(previous) != roles.get_role(self.user):
            role = roles.ROLE_NAMES[roles.get_role(self.user)]
            self.notifier.show(notices.Notice(notices.RULE, f"Su rol cambió a {role}."))

    def warn_other_accounts(self):
        """Al ingresar: en este teléfono puede haber muestras que otra cuenta no ha enviado."""
        count = len(self.queue.list_other_accounts())
        if count:
            self.notifier.show(notices.Notice(notices.RULE, describe_other_accounts(count, self.user)))

    def sync(self):
        """Al abrir, al ingresar y al recuperar la conexión: envía lo guardado y completa las listas."""
        self.queue.flush()
        self.place_sync.start()

    def refresh_lists(self):
        """Lo enviado en segundo plano aparece en el inicio y en las muestras."""
        if self.nav.current.name in ("home", "samples"):
            self.nav.refresh()

    def end_session(self):
        """Olvida el token y todo lo escrito por quien estaba dentro."""
        self.session.close()
        self.sample_draft = None
        self.outbox.clear()
        self.queue.reset()
        self.locator.cancel()
        self.nav.reset("login")

    def log_out(self):
        token = self.session.token
        self.end_session()
        self.revoke(token)

    def revoke(self, token, server_url=None):
        """Anula el token sin hacer esperar: la sesión local ya está cerrada."""
        self.tasks.run(lambda: self.api.log_out(token, server_url), lambda _result, _error: None)


def can_discard_other_accounts(user):
    """Son muestras ajenas: solo el Administrador, no el Admin. secundario."""
    return roles.get_role(user) == roles.ADMIN


def describe_other_accounts(count, user):
    noun = "muestra" if count == 1 else "muestras"
    advice = "" if can_discard_other_accounts(user) else " Pida a un Administrador que las revise."
    return f"Hay {count} {noun} de otra cuenta en este teléfono.{advice}"
