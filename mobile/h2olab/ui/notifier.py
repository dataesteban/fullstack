"""Único módulo de avisos: color, icono y texto. El éxito se cierra solo; los errores no."""

from kivy.clock import Clock
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.widget import Widget

from ..core import notices
from . import widgets

SUCCESS_SECONDS = 3.5
_STYLES = {
    notices.SUCCESS: ("check-circle-outline", "none"),
    notices.VALIDATION: ("alert-outline", "medium"),
    notices.RULE: ("cancel", "high"),
    notices.SESSION: ("lock-clock", "medium"),
    notices.SERVER: ("alert-octagon-outline", "high"),
    notices.OFFLINE: ("cloud-off-outline", "pending"),
}


class _Banner(BoxLayout):
    """El toque sobre el aviso no pasa a lo que haya detrás."""

    def on_touch_down(self, touch):
        return super().on_touch_down(touch) or self.collide_point(*touch.pos)


class Notifier:
    """Muestra un aviso a la vez, en el espacio que le reserva la pantalla."""

    def __init__(self, area):
        self._area = area
        self._banner = None
        self._expiry = None
        # Hueco que deja el aviso de éxito al cerrarse, para que los botones no cambien de sitio
        self._spacer = None
        self.current = None

    def show(self, notice):
        reserved = self._measure_reserved()
        self.clear()
        icon, tone = _STYLES[notice.kind]
        minimum = max(dp(56), reserved)
        banner = _Banner(size_hint_y=None, height=minimum, spacing=dp(10), padding=[dp(12), dp(4), 0, dp(4)])
        widgets.paint(banner, f"{tone}_bg", tone, 6)
        symbol = widgets.Icon(icon, 22, tone)
        symbol.pos_hint = {"center_y": 0.5}
        text = widgets.Text(notice.message, 14, tone, pos_hint={"center_y": 0.5})
        text.bind(height=lambda _w, height: setattr(banner, "height", max(minimum, height + dp(20))))
        banner.add_widget(symbol)
        banner.add_widget(text)
        banner.add_widget(widgets.IconButton("close", self._close, tone, "close-notice", 18))
        self._area.padding = [dp(8), dp(4)]
        self._area.add_widget(banner)
        self._banner, self.current = banner, notice
        if notice.kind == notices.SUCCESS:
            self._expiry = Clock.schedule_once(lambda _dt: self._close(), SUCCESS_SECONDS)

    def succeed(self, message):
        self.show(notices.Notice(notices.SUCCESS, message))

    def dismiss_errors(self):
        """Al cambiar de pantalla solo sigue visible la confirmación de éxito y se libera su hueco."""
        self.release()
        if self.current and self.current.kind != notices.SUCCESS:
            self.clear()

    def release(self):
        """Quita el hueco; solo al cambiar de pantalla o al desplazarse."""
        if self._spacer:
            self._area.remove_widget(self._spacer)
            self._spacer = None
            self._area.padding = [0, 0]

    def clear(self):
        """Quita el aviso y su espacio."""
        self.release()
        if self._banner:
            self._area.padding = [0, 0]
            self._remove_banner()

    def _close(self):
        """Cierre por tiempo o con la equis: el de éxito deja su hueco."""
        if self.current.kind != notices.SUCCESS:
            self.clear()
            return
        height = self._banner.height
        self._remove_banner()
        self._spacer = Widget(size_hint_y=None, height=height)
        self._area.add_widget(self._spacer)

    def _remove_banner(self):
        if self._expiry:
            self._expiry.cancel()
            self._expiry = None
        self._area.remove_widget(self._banner)
        self._banner = self.current = None

    def _measure_reserved(self):
        """Alto que ya ocupa un aviso de éxito o su hueco: el siguiente no puede ser menor."""
        if self._spacer:
            return self._spacer.height
        if self.current and self.current.kind == notices.SUCCESS:
            return self._banner.height
        return 0
