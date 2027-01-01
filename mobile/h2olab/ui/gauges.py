"""Los dos gráficos propios: la regla IRCA y la escala de un parámetro."""

from kivy.graphics import Color, Rectangle, RoundedRectangle
from kivy.metrics import dp
from kivy.uix.widget import Widget

from ..core.results import RULER_SEGMENTS, locate_on_scale
from . import theme

MARK_WIDTH = 4


class Ruler(Widget):
    """Cinco tramos con su ancho real y una marca en el valor."""

    def __init__(self, irca):
        super().__init__(size_hint_y=None, height=dp(20))
        self.irca = irca
        self.bind(pos=self._draw, size=self._draw)

    def _draw(self, *_):
        self.canvas.clear()
        start = 0
        with self.canvas:
            for end, key in RULER_SEGMENTS:
                Color(*theme.color(key))
                Rectangle(pos=(self.x + self.width * start / 100, self.y + dp(5)),
                          size=(max(0, self.width * (end - start) / 100 - dp(1)), dp(10)))
                start = end
            if self.irca is not None:
                Color(*theme.color("text"))
                offset = self.width * min(100, max(0, self.irca)) / 100 - dp(MARK_WIDTH) / 2
                # La marca no se sale de la regla en 0 ni en 100
                left = self.x + min(self.width - dp(MARK_WIDTH), max(0, offset))
                RoundedRectangle(pos=(left, self.y), size=(dp(MARK_WIDTH), dp(20)), radius=[dp(2)])


class Gauge(Widget):
    """Franja aceptable y marca de lo medido; la marca cambia de color si no cumple."""

    def __init__(self, parameter, value="", state=None):
        super().__init__(size_hint_y=None, height=dp(12))
        self.parameter, self.value, self.state = parameter, value, state
        self.bind(pos=self._draw, size=self._draw)

    def update(self, value, state):
        self.value, self.state = value, state
        self._draw()

    def _draw(self, *_):
        self.canvas.clear()
        position = locate_on_scale(self.parameter, self.value)
        if position is None:
            return
        start, width, mark = position
        with self.canvas:
            Color(*theme.color("surface2"))
            RoundedRectangle(pos=(self.x, self.y + dp(3)), size=(self.width, dp(6)), radius=[dp(3)])
            Color(*theme.color("none_bg"))
            Rectangle(pos=(self.x + self.width * start, self.y + dp(3)),
                      size=(max(dp(3), self.width * width), dp(6)))
            if mark is not None:
                Color(*theme.color({"no_cumple": "high", "cumple": "none"}.get(self.state, "muted")))
                left = self.x + min(self.width - dp(MARK_WIDTH), max(0, self.width * mark - dp(2)))
                RoundedRectangle(pos=(left, self.y), size=(dp(MARK_WIDTH), dp(12)), radius=[dp(2)])
