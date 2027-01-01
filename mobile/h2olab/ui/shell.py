"""Armazón: barra superior, aviso de sin conexión, contenido, pie y pestañas."""

from kivy.core.window import Window
from kivy.metrics import dp, sp
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label

from ..core import roles
from . import theme, widgets
from .navigation import FORMS
from .notifier import Notifier
from .screens.auth import LoginScreen, SettingsScreen
from .screens.home import HomeScreen, MoreScreen
from .screens.queue import QueueScreen
from .screens.records import RecordFormScreen, RecordListScreen
from .screens.result_form import ResultFormScreen
from .screens.results import ResultDetailScreen, ResultListScreen
from .screens.sample_form import SampleFormScreen
from .screens.samples import SampleDetailScreen, SampleListScreen

SCREENS = {
    "login": LoginScreen, "settings": SettingsScreen, "home": HomeScreen, "more": MoreScreen,
    "samples": SampleListScreen, "sample": SampleDetailScreen, "sample_form": SampleFormScreen,
    "results": ResultListScreen, "result": ResultDetailScreen, "result_form": ResultFormScreen,
    "queue": QueueScreen, "records": RecordListScreen, "record_form": RecordFormScreen,
}
QUEUE_TAB = ("queue", "cloud-upload-outline", "Por enviar")
TABS = (
    ("home", "home-outline", "Inicio"), ("samples", "test-tube", "Muestras"),
    ("results", "clipboard-check-outline", "Resultados"), QUEUE_TAB, ("more", "dots-horizontal", "Más"),
)


class Shell(FloatLayout):
    def __init__(self, ctx):
        super().__init__()
        self.ctx = ctx
        self.screen = None
        self.tabs = None
        self.route = None
        self._scroll_origin = None
        self.online = True
        self.column = widgets.BoxLayout(orientation="vertical", size_hint=(1, 1))
        self.add_widget(self.column)
        # El aviso ocupa su propio lugar en la columna: no tapa nada
        self.notice_area = widgets.Stack(gap=0)
        self.notifier = Notifier(self.notice_area)
        self._repaint_background = widgets.paint(self, "bg")

    def apply_theme(self, name):
        theme.use(name)
        app_theme = getattr(self.ctx, "app_theme", None)
        if app_theme is not None:
            app_theme.theme_style = "Dark" if name == "dark" else "Light"
        # Después del tema de KivyMD, que también cambia el fondo de la ventana
        Window.clearcolor = theme.color("bg")
        self._repaint_background()
        if self.ctx.nav.stack:
            self.ctx.nav.refresh()

    def show(self, route):
        """Dibuja la pantalla de una ruta."""
        if self.screen:
            self.screen.dispose()
        if route is not self.route:
            self.notifier.dismiss_errors()
        self.route = route
        self.screen = SCREENS[route.name](self.ctx, route.params)
        self.column.clear_widgets()
        if route.name != "login":
            self.column.add_widget(self._build_appbar())
        self.offline_strip = widgets.Stack(gap=0)
        self.column.add_widget(self.offline_strip)
        self._draw_offline_strip()
        self.column.add_widget(self.notice_area)
        self.column.add_widget(self.screen.build())
        self.screen.page.bind(on_scroll_start=self._mark_scroll, on_scroll_stop=self._release_after_scroll)
        footer = self.screen.build_footer()
        if footer:
            self.column.add_widget(footer)
        self.tabs = None
        if self.ctx.session.is_open and route.name not in FORMS:
            self.tabs = self._build_tabs()
            self.column.add_widget(self.tabs)
        self.screen.on_enter()

    # El hueco de un aviso se libera si la persona desplazó la pantalla, no con un simple toque

    def _mark_scroll(self, page, *_):
        self._scroll_origin = page.scroll_y

    def _release_after_scroll(self, page, *_):
        if page.scroll_y != self._scroll_origin:
            self.notifier.release()

    def set_online(self, online):
        if online == self.online:
            return
        self.online = online
        self._draw_offline_strip()
        if online and self.ctx.session.is_open:
            self.ctx.sync()

    def refresh_queue_status(self):
        """Actualiza el contador de Por enviar y, si está a la vista, su lista."""
        if self.tabs and self.ctx.session.is_open:
            self.column.remove_widget(self.tabs)
            self.tabs = self._build_tabs()
            self.column.add_widget(self.tabs)
        if self.route and self.route.name == "queue" and self.ctx.session.is_open:
            self.screen.render()

    def go_back(self):
        """Botón atrás: primero la pantalla, después la pila."""
        if self.screen and self.screen.handle_back():
            return True
        self.ctx.notifier.clear()
        return self.ctx.nav.back()

    def _draw_offline_strip(self):
        self.offline_strip.clear_widgets()
        if self.online:
            return
        strip = widgets.BoxLayout(size_hint_y=None, height=dp(44), padding=[dp(16), 0], spacing=dp(8))
        widgets.paint(strip, "surface2")
        icon = widgets.Icon("cloud-off-outline", 18)
        icon.pos_hint = {"center_y": 0.5}
        strip.add_widget(icon)
        captures = self.ctx.session.is_open and roles.is_admin(self.ctx.user)
        message = ("Sin conexión. Las muestras nuevas se guardan en el teléfono." if captures
                   else "Sin conexión con el servidor.")
        strip.add_widget(widgets.Text(message, 13, pos_hint={"center_y": 0.5}))
        self.offline_strip.add_widget(strip)

    def _build_appbar(self):
        bar = widgets.BoxLayout(size_hint_y=None, height=dp(56), padding=[dp(4), dp(4)], spacing=dp(2))
        widgets.paint(bar, "topbar")
        if self.screen.has_back:
            bar.add_widget(widgets.IconButton("arrow-left", self.go_back, "on_topbar", "back"))
        title = Label(text=self.screen.title, font_size=sp(20), font_name="RobotoMedium", halign="left",
                      valign="middle", shorten=True, color=theme.color("on_topbar"),
                      padding=[dp(4 if self.screen.has_back else 12), 0])
        title.bind(size=lambda w, size: setattr(w, "text_size", size))
        bar.add_widget(title)
        for icon, action, test_id in self.screen.list_actions():
            bar.add_widget(widgets.IconButton(icon, action, "on_topbar", test_id))
        return bar

    def _build_tabs(self):
        bar = widgets.BoxLayout(size_hint_y=None, height=dp(62))
        widgets.paint(bar, "side", "border")
        waiting = len(self.ctx.queue.list_items())
        for tab in TABS:
            # Quien no registra muestras solo la ve si le quedó algo por enviar
            if tab == QUEUE_TAB and not (waiting or roles.is_admin(self.ctx.user)):
                continue
            bar.add_widget(self._build_tab(*tab, waiting if tab == QUEUE_TAB else 0))
        return bar

    def _build_tab(self, name, icon, label, count=0):
        selected = self.screen.tab == name
        tab = widgets.Tappable(lambda: self._open_tab(name), f"tab-{name}", orientation="vertical",
                               padding=[0, dp(6), 0, dp(6)], spacing=dp(2))
        holder = widgets.BoxLayout(size_hint=(None, None), size=(dp(52), dp(28)), pos_hint={"center_x": 0.5},
                                   padding=[dp(14), dp(2)])
        if selected:
            widgets.paint(holder, "selected", None, 14)
        holder.add_widget(widgets.Icon(icon, 20, "accent" if selected else "muted", box=24))
        if count:
            holder.width = dp(66)
            holder.padding = [dp(10), dp(2), dp(4), dp(2)]
            holder.spacing = dp(4)
            holder.add_widget(_build_badge(count))
        tab.add_widget(holder)
        tab.add_widget(widgets.Text(label, 12, "text" if selected else "muted",
                                    "RobotoMedium" if selected else "Roboto", "center"))
        return tab

    def _open_tab(self, name):
        self.ctx.notifier.clear()
        self.ctx.nav.reset(name)


def _build_badge(count):
    badge = widgets.BoxLayout(size_hint=(None, None), size=(dp(22), dp(20)), pos_hint={"center_y": 0.5})
    widgets.paint(badge, "high_bg", "high", 10)
    badge.add_widget(Label(text=str(count), font_size=sp(12), font_name="RobotoMedium", color=theme.color("high")))
    badge.test_id = "queue-count"
    return badge
