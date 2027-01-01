"""La regla del IRCA y la escala de cada parámetro, dibujadas en un lienzo."""

import tkinter

from h2olab.core.formats import parse_number
from h2olab.core.results import RULER_SEGMENTS, locate_on_scale

from . import theme


class _Chart(tkinter.Canvas):
    def __init__(self, parent, height, width, background):
        self._background = background
        self._height = height
        scale = theme.get_scale(parent)
        super().__init__(parent, height=round(height * scale), width=round(width * scale), highlightthickness=0,
                         borderwidth=0)
        self.bind("<Configure>", lambda _e: self.redraw())
        theme.watch_theme(self, self.redraw)

    def redraw(self):
        self.delete("all")
        self.configure(bg=theme.current(self._background))
        width = self.winfo_width()
        if width > 1:
            self._paint(width, theme.get_scale(self))

    def _paint(self, width, scale):
        raise NotImplementedError


class Ruler(_Chart):
    """Cinco tramos con el ancho real de cada nivel y una marca en el valor."""

    def __init__(self, parent, irca, background="surface", width=260):
        self.irca = irca
        super().__init__(parent, 40, width, background)

    def set_irca(self, irca):
        self.irca = irca
        self.redraw()

    def _paint(self, width, scale):
        margin = 13 * scale
        span = width - 2 * margin
        start = 0
        for limit, tone in RULER_SEGMENTS:
            self.create_rectangle(margin + span * start / 100, 10 * scale, margin + span * limit / 100, 20 * scale,
                                  fill=theme.current(tone), outline=theme.current(self._background), tags="segment")
            start = limit
        for mark in (0, 35, 80, 100):
            self.create_text(margin + span * mark / 100, 31 * scale, text=str(mark), fill=theme.current("muted"),
                             font=theme.tk_font(self, 11))
        if self.irca is not None:
            x = margin + span * min(100, max(0, float(self.irca))) / 100
            self.create_polygon(x - 6 * scale, 1 * scale, x + 6 * scale, 1 * scale, x, 10 * scale,
                                fill=theme.current("text"), outline="", tags="mark")
            self.create_line(x, 9 * scale, x, 22 * scale, fill=theme.current("text"), width=2 * scale, tags="mark")


class Gauge(_Chart):
    """La franja aceptable y la marca de lo medido; la marca cambia de color si no cumple."""

    def __init__(self, parent, parameter, value="", status=None, background="surface", width=120):
        self.parameter = parameter
        self.value = value
        self.status = status
        super().__init__(parent, 16, width, background)

    def set_value(self, value, status=None):
        self.value = value
        self.status = status
        self.redraw()

    def _paint(self, width, scale):
        position = locate_on_scale(self.parameter, self.value)
        if position is None:
            return
        start, span, mark = position
        margin = 4 * scale
        usable = width - 2 * margin
        self.create_rectangle(margin, 5 * scale, width - margin, 11 * scale, fill=theme.current("surface2"),
                              outline=theme.current("border"))
        left = margin + usable * start
        self.create_rectangle(left, 5 * scale, left + max(3 * scale, usable * span), 11 * scale,
                              fill=theme.current("none_bg"), outline=theme.current("none"), tags="range")
        if mark is None or parse_number(self.value) is None:
            return
        tone = {"cumple": "none", "no_cumple": "high"}.get(self.status, "text")
        x = margin + usable * mark
        self.create_rectangle(x - 2 * scale, 1 * scale, x + 2 * scale, 15 * scale, fill=theme.current(tone),
                              outline="", tags="mark")
