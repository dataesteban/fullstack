"""Tablero de inicio y menú Más."""

from kivy.uix.label import Label
from kivy.metrics import dp, sp

from ...core import modules, roles, samples
from ...core.results import describe_level
from .. import theme, widgets
from .base import Screen
from .samples import make_sample_row

PENDING_PREVIEW = 5


def toggle_theme(ctx):
    name = "light" if theme.get_name() == "dark" else "dark"
    ctx.settings.save_theme(name)
    ctx.shell.apply_theme(name)


def theme_action(ctx):
    icon = "weather-sunny" if theme.get_name() == "dark" else "weather-night"
    return icon, lambda: toggle_theme(ctx), "toggle-theme"


class HomeScreen(Screen):
    title = "h2o-lab"
    tab = "home"

    def list_actions(self):
        return [theme_action(self.ctx)]

    def build(self):
        user = self.ctx.user
        first_name = (user["name"] or "").split(" ")[0]
        self.page.add(widgets.Stack(
            widgets.Text(f"Hola, {first_name}", 22, weight="RobotoMedium"),
            widgets.Text(roles.ROLE_NAMES[roles.get_role(user)], 14, "muted"), gap=2))
        if roles.is_admin(user):
            self.page.add(widgets.ThemedButton("Registrar muestra", lambda: self.ctx.nav.open("sample_form"),
                                         "plus", "primary", "new-sample"))
        # El saludo y el registro no dependen del servidor: sin señal se puede capturar
        self.summary = widgets.Stack(gap=14)
        self.page.add(self.summary)
        return self.page

    def on_enter(self):
        self.load(lambda: samples.load_overview(self.ctx.api), self._show, self.summary)

    def _show(self, overview):
        self.summary.add_widget(widgets.ListPanel([
            self._tile(overview, samples.FILTER_PENDING, "Pendientes", "Muestras sin resultado",
                       "clock-outline", "pending"),
            self._tile(overview, samples.FILTER_WITH_RESULT, "Con resultado", "Analizadas",
                       "clipboard-check-outline", "pending"),
            self._tile(overview, samples.FILTER_UNSUITABLE, "No aptas", "Requieren aviso al cliente",
                       "alert-octagon-outline", "high"),
        ]))
        self.summary.add_widget(widgets.Heading("Por analizar"))
        pending = samples.filter_samples(overview, samples.FILTER_PENDING)[::-1]
        if pending:
            self.summary.add_widget(widgets.ListPanel(
                [make_sample_row(self.ctx, item, describe_level(None)) for item in pending[:PENDING_PREVIEW]]))
        else:
            self.summary.add_widget(widgets.EmptyState("No hay muestras pendientes."))

    def _tile(self, overview, state, label, note, icon, tone):
        count = Label(text=str(len(samples.filter_samples(overview, state))), font_name="RobotoLight",
                      font_size=sp(34), color=theme.color("text"), size_hint=(None, None), size=(dp(56), dp(44)))
        chip = widgets.Chip(label, icon, tone)
        return widgets.ListRow(note, "", chip, lambda: self.ctx.nav.open("samples", filter=state),
                               leading=count, test_id=f"tile-{state}")


class MoreScreen(Screen):
    title = "Más"
    tab = "more"

    def list_actions(self):
        return [theme_action(self.ctx)]

    def build(self):
        user = self.ctx.user
        self.page.add(widgets.Text(f"{user['name']}, {roles.ROLE_NAMES[roles.get_role(user)]}", 14, "muted"))
        if roles.is_admin(user):
            self.page.add(widgets.ListPanel([
                self._link(module.title, module.icon, "records", module=module.path)
                for module in modules.MODULES.values()
            ]))
        self.page.add(widgets.ListPanel([
            self._link("Ajustes del servidor", "cog-outline", "settings"),
            widgets.ListRow("Cerrar sesión", on_press=lambda: self.confirm_leaving_queue("Cerrar sesión", self.ctx.log_out),
                            leading=widgets.Icon("logout", 22, "muted"), test_id="log-out"),
        ]))
        return self.page

    def _link(self, label, icon, route, **params):
        return widgets.ListRow(label, on_press=lambda: self.ctx.nav.open(route, **params),
                               leading=widgets.Icon(icon, 22, "muted"))
