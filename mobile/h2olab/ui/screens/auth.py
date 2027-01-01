"""Ingreso y ajustes del servidor."""

from kivy.metrics import dp
from kivy.uix.anchorlayout import AnchorLayout

from ...core import notices
from ...core.settings import normalize_server_url
from .. import widgets
from .base import Screen


class LoginScreen(Screen):
    def build(self):
        self.email = widgets.TextField("Correo", keyboard="mail", test_id="email",
                                       on_enter=lambda: setattr(self.password.input, "focus", True))
        self.password = widgets.TextField("Contraseña", password=True, test_id="password",
                                          on_enter=self.submit)
        self.button = widgets.ThemedButton("Iniciar sesión", self.submit, kind="primary", test_id="log-in")
        brand = widgets.BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(10))
        brand.add_widget(widgets.Icon("water", 40, "accent"))
        brand.add_widget(widgets.Text("h2o-lab", 30, weight="RobotoMedium", pos_hint={"center_y": 0.5}))
        form = widgets.Stack(
            brand, widgets.Text("Laboratorio de calidad del agua", 14, "muted"),
            self.email, self.password, self.button,
            widgets.ThemedButton("Ajustes del servidor", self._open_settings, "cog-outline"),
            gap=16, pad=24,
        )
        holder = AnchorLayout(anchor_y="center")
        holder.add_widget(form)
        return holder

    def _open_settings(self):
        self.ctx.notifier.clear()
        self.ctx.nav.open("settings")

    def submit(self):
        email, password = self.email.value.strip(), self.password.value
        self.email.set_error("" if email else "Escriba su correo.")
        self.password.set_error("" if password else "Escriba su contraseña.")
        if not (email and password):
            return
        self.ctx.notifier.clear()
        self.request(lambda: self.ctx.api.log_in(email, password), self._enter, button=self.button, on_error=self._reject, busy_text="Ingresando...")

    def _enter(self, data):
        self.password.value = ""
        self.ctx.session.open(data["token"], data["usuario"])
        self.ctx.nav.reset("home")
        self.ctx.sync()
        self.ctx.warn_other_accounts()

    def _reject(self, error):
        fields = {"email": self.email, "password": self.password}
        if error.fields:
            self.show_field_errors(fields, error)
        elif error.status == 401:
            # Aquí 401 son credenciales erradas, no una sesión vencida
            self.ctx.notifier.show(notices.Notice(notices.RULE, error.message))
        else:
            self.ctx.report_error(error)


class SettingsScreen(Screen):
    title = "Ajustes del servidor"
    tab = "more"
    has_back = True

    def build(self):
        self.server = widgets.TextField("Dirección del servidor", self.ctx.settings.server_url,
                                        keyboard="url", test_id="server")
        self.test_button = widgets.ThemedButton("Probar conexión", self.test_connection, "lan-connect")
        self.status = widgets.Stack(gap=6)
        self.page.add(self.server)
        self.page.add(widgets.Text(
            "La entrega quien administra el laboratorio. En el teléfono es la IP del PC, "
            "por ejemplo 192.168.1.20.", 13, "muted"))
        self.page.add(self.test_button)
        self.page.add(self.status)
        self.page.add(widgets.ThemedButton("Guardar ajustes", self.save, "check", "primary"))
        return self.page

    def test_connection(self):
        url = normalize_server_url(self.server.value)
        self.status.clear_widgets()
        self.request(lambda: self.ctx.api.check_server(url), lambda _none: self._show_status(None),
                     button=self.test_button, on_error=self._show_status,
                     busy_text="Probando...")

    def save(self):
        changes_server = normalize_server_url(self.server.value) != self.ctx.settings.server_url
        if changes_server and self.ctx.session.is_open:
            self.confirm_leaving_queue("Cambiar de servidor", self._apply)
        else:
            self._apply()

    def _apply(self):
        previous, token = self.ctx.settings.server_url, self.ctx.session.token
        self.ctx.settings.save_server_url(self.server.value)
        self.ctx.notifier.succeed(notices.SAVED)
        if previous != self.ctx.settings.server_url and self.ctx.session.is_open:
            # El token pertenece al otro servidor
            self.ctx.end_session()
            self.ctx.revoke(token, previous)
        else:
            self.ctx.nav.back()

    def _show_status(self, error):
        self.status.clear_widgets()
        if error is None:
            self.status.add_widget(widgets.Chip("El servidor responde", "check-circle-outline", "none"))
        else:
            self.status.add_widget(widgets.Text(error.message, 14, "danger"))
