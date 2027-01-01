"""Ingreso y ajustes del servidor."""

import customtkinter as ctk

from h2olab.core.errors import ConnectionFailed

from .. import theme, widgets
from ..config import parse_server_url
from ..shell import theme_icon
from .base import View

CARD_WIDTH = 380

FOCUS_DELAY_MS = 200
BAD_ADDRESS = "Escriba una dirección válida, por ejemplo 192.168.1.10."


class _CardView(View):
    """Panel centrado sobre el azul de la barra."""

    def build_card(self):
        self.configure(fg_color=theme.color("topbar"))
        self.card = widgets.Panel(self)
        self.card.place(relx=0.5, rely=0.5, anchor="center")
        self.body = ctk.CTkFrame(self.card, fg_color="transparent")
        self.body.pack(padx=24, pady=18)
        ctk.CTkFrame(self.body, width=CARD_WIDTH - 48, height=1, fg_color="transparent").pack()

    def show(self, widget, pady=5):
        widget.pack(fill="x", pady=pady)
        return widget


class LoginView(_CardView):
    def start(self):
        self.build_card()
        top = self.show(ctk.CTkFrame(self.body, fg_color="transparent"), 0)
        ctk.CTkLabel(top, text=" h2o-lab", image=theme.icon_image("water", "accent", 32), compound="left",
                     font=theme.font(24, "bold"), text_color=theme.color("text")).pack(side="left")
        self.settings_button = widgets.IconButton(top, "cog-outline", "Ajustes del servidor",
                                                  self.window.show_settings)
        self.settings_button.pack(side="right")
        self.theme_button = widgets.IconButton(top, theme_icon(), "Cambiar tema", self.window.toggle_theme)
        self.theme_button.pack(side="right", padx=4)
        self.show(widgets.Text(self.body, "Laboratorio de calidad del agua", 14, "muted", wrap=False))
        self.fields = {"email": widgets.Field(self.body, "Correo"),
                       "password": widgets.Field(self.body, "Contraseña", password=True)}
        for field in self.fields.values():
            self.show(field)
            field.entry.bind("<Return>", lambda _e: self.log_in(), add="+")
        self.button = self.show(widgets.Button(self.body, "Iniciar sesión", self.log_in, "primary", height=40), 10)
        # Al arrancar, la ventana todavía no se muestra y after_idle perdería el foco
        self.after(FOCUS_DELAY_MS, self.fields["email"].focus)

    def refresh_theme_button(self):
        self.theme_button.configure(image=theme.icon_image(theme_icon()))

    def log_in(self):
        email, password = self.fields["email"].get().strip(), self.fields["password"].get()
        missing = {}
        if not email:
            missing["email"] = "Escriba su correo."
        if not password:
            missing["password"] = "Escriba su contraseña."
        self.mark_fields(missing)
        if missing:
            return
        self.request(lambda: self.ctx.api.log_in(email, password), self._enter, key="log-in", button=self.button,
                     on_error=self._reject)

    def _enter(self, data):
        self.ctx.session.open(data["token"], data["usuario"])
        self.window.open_session()

    def _reject(self, error):
        if error.fields:
            self.reject_fields(error)
            return
        # Aquí un 401 es una clave errada, no una sesión vencida: se muestra el mensaje del servidor
        self.fields["password"].set("")
        if error.status in (401, 403):
            self.fields["password"].set_error(error.message)
        else:
            self.ctx.report_error(error)


class SettingsView(_CardView):
    def start(self):
        self.build_card()
        self.show(widgets.Text(self.body, "Ajustes del servidor", 22, weight="medium", wrap=False))
        self.fields = {"server": widgets.Field(
            self.body, "Dirección del servidor", self.ctx.settings.server_url,
            hint="La entrega quien administra el laboratorio. Basta la IP.")}
        self.show(self.fields["server"])
        self.result = self.show(widgets.Text(self.body, "", 13, "muted"))
        self.test_button = self.show(widgets.Button(self.body, "Probar conexión", self.test))
        self.save_button = self.show(widgets.Button(self.body, "Guardar ajustes", self.save, "primary"))
        self.back_button = self.show(widgets.Button(self.body, "Volver al ingreso", self.window.show_login, "ghost"))
        self.fields["server"].entry.bind("<Return>", lambda _e: self.save(), add="+")
        self.after_idle(self.fields["server"].focus)

    def refresh_theme_button(self):
        """Esta pantalla no tiene botón de tema."""

    def _read_address(self):
        """La dirección escrita, o None después de marcar el campo."""
        url = parse_server_url(self.fields["server"].get())
        self.fields["server"].set_error("" if url else BAD_ADDRESS)
        return url

    def test(self):
        url = self._read_address()
        if url is None:
            self.result.configure(text="")
            return

        def report(message, tone):
            self.result.configure(text=message, text_color=theme.color(tone))

        def fail(error):
            report("No hay respuesta en esa dirección." if isinstance(error, ConnectionFailed) else error.message,
                   "danger")

        report("Probando…", "muted")
        self.request(lambda: self.ctx.api.check_server(url), lambda _r: report("El servidor responde.", "none"),
                     key="test-server", button=self.test_button, on_error=fail)

    def save(self):
        url = self._read_address()
        if url is None:
            return
        try:
            self.ctx.settings.save_server_url(url)
        except OSError:
            self.fields["server"].set_error("No se pudo guardar config.ini: la carpeta no permite escribir.")
            return
        self.window.show_login()
        self.window.succeed("Ajustes guardados.")
