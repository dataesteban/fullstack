"""Ventanas emergentes: confirmación, lista de opciones, fecha y hora."""

import calendar
from datetime import date

from kivy.metrics import dp, sp
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.modalview import ModalView
from kivy.uix.recycleboxlayout import RecycleBoxLayout
from kivy.uix.recycleview import RecycleView
from kivy.uix.recycleview.views import RecycleDataViewBehavior

from ..core.formats import fold_text
from . import theme, widgets

SEARCH_FROM_OPTIONS = 9
MONTHS = ("Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto", "Septiembre", "Octubre",
          "Noviembre", "Diciembre")
WEEKDAYS = ("Lu", "Ma", "Mi", "Ju", "Vi", "Sá", "Do")
CELL = 44
MINUTE_STEP = 5


class _Sheet(ModalView):
    """Caja centrada; el botón atrás la cierra."""

    def __init__(self, content, height):
        super().__init__(size_hint=(0.92, None), height=height, background="",
                         background_color=(0, 0, 0, 0), overlay_color=(0, 0, 0, 0.6))
        widgets.paint(content, "surface", "border", 8)
        self.add_widget(content)


class ConfirmDialog(_Sheet):
    def __init__(self, title, message, confirm_text, on_confirm, danger=False):
        accept = widgets.ThemedButton(confirm_text, self._accept, kind="danger" if danger else "primary",
                                test_id="confirm")
        content = widgets.Stack(
            widgets.Text(title, 18, weight="RobotoMedium"), widgets.Text(message, 14),
            widgets.Row(widgets.ThemedButton("Cancelar", self.dismiss), accept), gap=14, pad=18,
        )
        super().__init__(content, dp(180))
        content.bind(height=self.setter("height"))
        self.height = content.height
        self._on_confirm = on_confirm

    def _accept(self):
        self.dismiss()
        self._on_confirm()


class _OptionRow(RecycleDataViewBehavior, widgets.Tappable):
    """Fila reutilizable de la lista de opciones."""

    def __init__(self, **kwargs):
        super().__init__(padding=[dp(16), 0], **kwargs)
        self.label = Label(font_size=sp(15), halign="left", valign="middle")
        self.label.bind(size=lambda w, size: setattr(w, "text_size", size))
        self.add_widget(self.label)
        self._choose = None

    def refresh_view_attrs(self, view, index, data):
        self.label.text = data["caption"]
        self.label.color = theme.color("accent" if data["selected"] else "text")
        self.label.font_name = "RobotoMedium" if data["selected"] else "Roboto"
        self.test_id = data["caption"]
        self._choose = data["choose"]

    def on_release(self):
        self._choose()


class OptionDialog(_Sheet):
    """Lista de (valor, texto); con muchas opciones se puede buscar."""

    def __init__(self, title, options, selected, on_choose):
        self._options = list(options)
        self._selected = selected
        self._on_choose = on_choose
        self.list = RecycleView(do_scroll_x=False, bar_width=dp(3))
        layout = RecycleBoxLayout(orientation="vertical", size_hint_y=None, default_size=(None, dp(48)),
                                  default_size_hint=(1, None))
        layout.bind(minimum_height=layout.setter("height"))
        self.list.add_widget(layout)
        self.list.viewclass = _OptionRow

        content = widgets.BoxLayout(orientation="vertical", spacing=dp(8), padding=dp(12))
        content.add_widget(widgets.Text(title, 16, weight="RobotoMedium"))
        searchable = len(self._options) >= SEARCH_FROM_OPTIONS
        if searchable:
            self.search = widgets.TextField("Buscar", on_change=self._filter, test_id="option-search")
            content.add_widget(self.search)
        content.add_widget(self.list)
        height = dp(64 + 48 * len(self._options) + (84 if searchable else 0))
        super().__init__(content, min(dp(620), height))
        self._filter("")

    def _filter(self, text):
        needle = fold_text(text.strip())
        self.list.data = [
            {"caption": caption, "selected": value == self._selected, "choose": self._make_choice(value)}
            for value, caption in self._options if needle in fold_text(caption)
        ]

    def _make_choice(self, value):
        def choose():
            self.dismiss()
            self._on_choose(value)

        return choose


class DateDialog(_Sheet):
    """Calendario en español; value y la fecha elegida van como AAAA-MM-DD."""

    def __init__(self, value, on_choose):
        try:
            self.selected = date.fromisoformat(str(value))
        except ValueError:
            self.selected = date.today()
        self._month = self.selected.replace(day=1)
        self._on_choose = on_choose
        self.body = widgets.Stack(gap=8, pad=12)
        super().__init__(self.body, dp(470))
        self._draw()

    def _draw(self):
        self.body.clear_widgets()
        self.body.add_widget(self._build_header("month", f"{MONTHS[self._month.month - 1]}", 1))
        self.body.add_widget(self._build_header("year", str(self._month.year), 12))
        grid = GridLayout(cols=7, size_hint_y=None, height=dp(CELL * 7))
        for name in WEEKDAYS:
            grid.add_widget(Label(text=name, font_size=sp(13), color=theme.color("muted")))
        weeks = calendar.Calendar().monthdayscalendar(self._month.year, self._month.month)
        for day in [day for week in weeks for day in week] + [0] * 7 * (6 - len(weeks)):
            grid.add_widget(self._build_day(day) if day else Label())
        self.body.add_widget(grid)
        self.body.add_widget(widgets.ThemedButton("Cancelar", self.dismiss))

    def _build_header(self, unit, caption, months):
        row = widgets.BoxLayout(size_hint_y=None, height=dp(widgets.TOUCH))
        row.add_widget(widgets.IconButton("chevron-left", lambda: self._move(-months), test_id=f"previous-{unit}"))
        row.add_widget(Label(text=caption, font_size=sp(17), font_name="RobotoMedium", color=theme.color("text")))
        row.add_widget(widgets.IconButton("chevron-right", lambda: self._move(months), test_id=f"next-{unit}"))
        return row

    def _build_day(self, day):
        value = self._month.replace(day=day)
        return _build_cell(str(day), value == self.selected, lambda: self._choose(value), f"day-{day}")

    def _move(self, months):
        index = self._month.year * 12 + self._month.month - 1 + months
        self._month = date(index // 12, index % 12 + 1, 1)
        self._draw()

    def _choose(self, value):
        self.dismiss()
        self._on_choose(value.isoformat())


class TimeDialog(_Sheet):
    """Hora de 24 horas y minutos; value y la hora elegida van como HH:MM."""

    def __init__(self, value, on_choose):
        try:
            self.hour, self.minute = (int(part) for part in str(value).split(":")[:2])
        except ValueError:
            self.hour, self.minute = 8, 0
        self._on_choose = on_choose
        self.body = widgets.Stack(gap=8, pad=12)
        super().__init__(self.body, dp(560))
        self._draw()

    def _draw(self):
        self.body.clear_widgets()
        self.body.add_widget(widgets.Text(f"{self.hour:02d}:{self.minute:02d}", 34, weight="RobotoLight",
                                          halign="center"))
        self.body.add_widget(widgets.Text("Hora", 13, "muted"))
        self.body.add_widget(self._build_grid(range(24), self.hour, "hour"))
        self.body.add_widget(widgets.Text("Minutos", 13, "muted"))
        self.body.add_widget(self._build_grid(range(0, 60, MINUTE_STEP), self.minute, "minute"))
        fine = widgets.Row(widgets.ThemedButton("- 1 min", lambda: self._set("minute", (self.minute - 1) % 60)),
                           widgets.ThemedButton("+ 1 min", lambda: self._set("minute", (self.minute + 1) % 60)))
        self.body.add_widget(fine)
        self.body.add_widget(widgets.Row(widgets.ThemedButton("Cancelar", self.dismiss),
                                         widgets.ThemedButton("Aceptar", self._accept, kind="primary",
                                                              test_id="accept-time")))

    def _build_grid(self, values, selected, unit):
        rows = -(-len(values) // 6)
        grid = GridLayout(cols=6, size_hint_y=None, height=dp(CELL * rows))
        for value in values:
            grid.add_widget(_build_cell(f"{value:02d}", value == selected,
                                        lambda value=value: self._set(unit, value), f"{unit}-{value}"))
        return grid

    def _set(self, unit, value):
        setattr(self, unit, value)
        self._draw()

    def _accept(self):
        self.dismiss()
        self._on_choose(f"{self.hour:02d}:{self.minute:02d}")


def _build_cell(caption, selected, on_press, test_id):
    cell = widgets.Tappable(on_press, test_id, padding=dp(2))
    face = Label(text=caption, font_size=sp(15), color=theme.color("on_accent" if selected else "text"))
    if selected:
        widgets.paint(face, "accent_fill", None, 6)
    cell.add_widget(face)
    return cell
