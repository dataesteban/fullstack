"""Servicios que comparten las pantallas."""

import time

from h2olab.core import notices, roles

# F5 y volver a la ventana consultan el perfil como máximo una vez en este tiempo
PROFILE_MAX_AGE_SECONDS = 60


class AppContext:
    def __init__(self, api, session, settings, tasks):
        self.api = api
        self.session = session
        self.settings = settings
        self.tasks = tasks
        # Los pone la ventana al construir la interfaz
        self.window = None
        self._profile_asked = None

    @property
    def user(self):
        return self.session.user

    def report_error(self, error, shown_fields=()):
        """Avisa el error; con la sesión vencida vuelve al ingreso."""
        notice = notices.describe_error(error, shown_fields)
        if notice.kind == notices.OFFLINE:
            self.window.set_online(False)
        if notice.kind == notices.SESSION and self.session.is_open:
            self.end_session()
        self.window.notify(notice)
        if error.status == 403 and self.session.is_open:
            self.refresh_profile()

    def refresh_profile_if_stale(self):
        asked = self._profile_asked
        if asked is None or time.monotonic() - asked >= PROFILE_MAX_AGE_SECONDS:
            self.refresh_profile()

    def refresh_profile(self):
        """Si un administrador cambió el rol, se redibujan el menú y los botones."""
        self._profile_asked = time.monotonic()
        generation = self.session.generation

        def apply(user, error):
            if generation != self.session.generation:
                return
            if error:
                # Solo la sesión vencida cambia algo; avisar otro 403 repetiría la consulta sin fin
                if error.status == 401:
                    self.report_error(error)
                return
            changed = roles.get_role(user) != roles.get_role(self.user)
            self.session.update_user(user)
            if changed:
                self.window.apply_role_change()

        self.tasks.run(self.api.get_profile, apply, key="profile")

    def end_session(self):
        """Olvida el token y todo lo escrito por quien estaba dentro."""
        self.session.close()
        self.window.show_login()

    def log_out(self):
        token = self.session.token
        self.end_session()
        # El servidor se avisa sin hacer esperar: la sesión local ya está cerrada
        self.tasks.run(lambda: self.api.log_out(token), lambda _result, _error: None)
