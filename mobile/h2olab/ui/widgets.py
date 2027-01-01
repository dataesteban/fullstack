"""Componentes del diseño: contenedores, texto, botones, campos y filas."""

from kivy.graphics import Color, Line, Rectangle, RoundedRectangle
from kivy.metrics import dp, sp
from kivy.uix.anchorlayout import AnchorLayout
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget
from kivymd.icon_definitions import md_icons

from . import theme

TOUCH = 48
FIELD_HEIGHT = 52


def paint(widget, fill=None, border=None, radius=0, width=1.0):
    """Fondo y borde redondeados que siguen al widget. Devuelve cómo repintar."""
    colors = {"fill": fill, "border": border, "width": width}

    def redraw(*_):
        widget.canvas.before.clear()
        with widget.canvas.before:
            if colors["fill"]:
                Color(*theme.color(colors["fill"]))
                RoundedRectangle(pos=widget.pos, size=widget.size, radius=[dp(radius)])
            if colors["border"]:
                Color(*theme.color(colors["border"]))
                Line(rounded_rectangle=(*widget.pos, *widget.size, dp(radius)), width=colors["width"])

    def update(**changes):
        colors.update(changes)
        redraw()

    widget.bind(pos=redraw, size=redraw)
    redraw()
    return update


class Stack(BoxLayout):
    """Columna que crece con su contenido."""

    def __init__(self, *children, gap=12, pad=0, **kwargs):
        # Alto 0 de partida: sin hijos, minimum_height no cambia y se quedaría con el alto por defecto
        super().__init__(orientation="vertical", spacing=dp(gap), padding=dp(pad), size_hint_y=None, height=0,
                         **kwargs)
        self.bind(minimum_height=self.setter("height"))
        for child in children:
            if child is not None:
                self.add_widget(child)


class Row(BoxLayout):
    """Fila de alto igual al de su hijo más alto."""

    def __init__(self, *children, gap=10, **kwargs):
        super().__init__(spacing=dp(gap), size_hint_y=None, height=0, **kwargs)
        for child in children:
            if child is not None:
                self.add_widget(child)
                child.bind(height=self._fit)
        self._fit()

    def _fit(self, *_):
        self.height = max((child.height for child in self.children), default=0)


def Panel(*children, gap=8, pad=14, fill="surface", border="border"):
    panel = Stack(*children, gap=gap, pad=pad)
    paint(panel, fill, border, 8)
    return panel


class Text(Label):
    """Texto que se ajusta al ancho y ocupa solo el alto que necesita."""

    def __init__(self, value, size=14, tone="text", weight="Roboto", halign="left", **kwargs):
        super().__init__(
            text=str(value), font_size=sp(size), color=theme.color(tone), font_name=weight,
            halign=halign, valign="middle", size_hint_y=None, **kwargs
        )
        self.bind(width=lambda _w, width: setattr(self, "text_size", (width, None)))
        self.bind(texture_size=lambda _w, size_: setattr(self, "height", size_[1]))


class Icon(Label):
    def __init__(self, name, size=20, tone="text", box=None):
        side = dp(box or size + 4)
        super().__init__(
            text=md_icons[name], font_name="Icons", font_size=sp(size), color=theme.color(tone),
            size_hint=(None, None), size=(side, side)
        )
        self.name = name


class Tappable(ButtonBehavior, BoxLayout):
    """Zona que se toca; test_id la identifica en las pruebas."""

    # Bloqueada mientras se envía el formulario; keeps_working la excluye del bloqueo
    locked = False
    keeps_working = False

    def __init__(self, on_press=None, test_id="", **kwargs):
        super().__init__(**kwargs)
        self.test_id = test_id
        if on_press:
            self.bind(on_release=lambda *_: on_press())

    def on_touch_down(self, touch):
        # Sin consumir el toque: la pantalla se puede seguir desplazando
        if self.locked:
            return False
        return super().on_touch_down(touch)


def set_locked(root, locked):
    """Bloquea o libera campos y selectores; lo que ya era de solo lectura no cambia."""
    for widget in root.walk(restrict=True):
        if isinstance(widget, _Input):
            if locked and not widget.readonly:
                widget.focus = False
                widget.readonly = widget.locked = True
            elif not locked and widget.locked:
                widget.readonly = widget.locked = False
            widget.opacity = 0.6 if widget.locked else 1
        elif isinstance(widget, Tappable) and not widget.keeps_working:
            widget.locked = locked
            widget.opacity = 0.6 if locked else 1


_BUTTON_KINDS = {
    "primary": ("accent_fill", None, "on_accent"),
    "normal": ("surface", "field_border", "text"),
    "danger": ("surface", "danger", "danger"),
}


class ThemedButton(Tappable):
    def __init__(self, text, on_press=None, icon=None, kind="normal", test_id="", **kwargs):
        super().__init__(on_press, test_id or text, size_hint_y=None, height=dp(TOUCH), **kwargs)
        fill, border, tone = _BUTTON_KINDS[kind]
        paint(self, fill, border, 6)
        content = BoxLayout(size_hint=(None, None), height=dp(24), spacing=dp(8))
        content.bind(minimum_width=content.setter("width"))
        if icon:
            content.add_widget(Icon(icon, 20, tone, box=24))
        self.label = Label(text=text, font_size=sp(14), font_name="RobotoMedium", color=theme.color(tone),
                           size_hint=(None, 1))
        self.label.bind(texture_size=lambda _w, size: setattr(self.label, "width", size[0]))
        content.add_widget(self.label)
        anchor = AnchorLayout()
        anchor.add_widget(content)
        self.add_widget(anchor)
        self._text = text

    def set_busy(self, busy, busy_text="Guardando..."):
        """Mientras hay una petición en curso no admite otro toque."""
        self.disabled = busy
        self.label.text = busy_text if busy else self._text
        self.opacity = 0.6 if busy else 1


class IconButton(Tappable):
    def __init__(self, name, on_press, tone="text", test_id="", size=22):
        super().__init__(on_press, test_id or name, size_hint=(None, None), size=(dp(TOUCH), dp(TOUCH)))
        anchor = AnchorLayout()
        anchor.add_widget(Icon(name, size, tone))
        self.add_widget(anchor)


class FieldBox(Stack):
    """Etiqueta encima, control y mensaje de error debajo."""

    def __init__(self, label, control, **kwargs):
        super().__init__(gap=4, **kwargs)
        self.add_widget(Text(label, 13, "muted", "RobotoMedium"))
        self.add_widget(control)
        self._error = None

    def set_error(self, message):
        if self._error:
            self.remove_widget(self._error)
            self._error = None
        if message:
            self._error = Text(message, 13, "danger")
            self.add_widget(self._error)

    @property
    def error(self):
        return self._error.text if self._error else ""


class _Input(TextInput):
    def insert_text(self, substring, from_undo=False):
        room = self.max_length - len(self.text) if self.max_length else len(substring)
        return super().insert_text(substring[:max(0, room)], from_undo=from_undo)

    max_length = 0
    locked = False


class TextField(FieldBox):
    def __init__(self, label, value="", on_change=None, keyboard="text", password=False, max_length=0,
                 multiline=False, on_leave=None, on_enter=None, test_id="", readonly=False, align="left"):
        self.input = _Input(
            text="" if value is None else str(value), multiline=multiline, password=password,
            input_type=keyboard, keyboard_suggestions=False, write_tab=False, readonly=readonly,
            font_size=sp(16), background_normal="", background_active="", background_color=(0, 0, 0, 0),
            foreground_color=theme.color("muted" if readonly else "text"), cursor_color=theme.color("accent"),
            padding=[dp(12), dp(15), dp(12), dp(10)], halign=align,
        )
        self.input.max_length = max_length
        self.input.test_id = test_id or label
        # El fondo va en una caja aparte: el canvas propio de TextInput pone el color del texto
        box = BoxLayout(size_hint_y=None, height=dp(88 if multiline else FIELD_HEIGHT))
        self._repaint = paint(box, "surface2" if readonly else "surface", "field_border", 6)
        box.add_widget(self.input)
        self.input.bind(focus=self._on_focus)
        if on_change:
            self.input.bind(text=lambda _w, text: on_change(text))
        if on_enter:
            self.input.bind(on_text_validate=lambda *_: on_enter())
        self._on_leave = on_leave
        super().__init__(label, box)

    @property
    def value(self):
        return self.input.text

    @value.setter
    def value(self, text):
        self.input.text = "" if text is None else str(text)

    def _on_focus(self, _widget, focused):
        self._repaint(border="accent" if focused else "field_border", width=1.6 if focused else 1.0)
        if not focused and self._on_leave:
            self._on_leave()


class PickerField(FieldBox):
    """Campo que se llena tocándolo: listas, fechas y horas."""

    def __init__(self, label, text, icon, on_press, placeholder="Elegir", test_id=""):
        control = Tappable(on_press, test_id or label, size_hint_y=None, height=dp(FIELD_HEIGHT),
                           padding=[dp(12), 0, dp(8), 0], spacing=dp(6))
        paint(control, "surface", "field_border", 6)
        self.caption = Label(font_size=sp(16), halign="left", valign="middle", shorten=True)
        self.caption.bind(size=lambda w, size: setattr(w, "text_size", size))
        self._placeholder = placeholder
        self.show(text)
        control.add_widget(self.caption)
        control.add_widget(Icon(icon, 20, "muted", box=24))
        control.children[0].pos_hint = {"center_y": 0.5}
        super().__init__(label, control)

    def show(self, text):
        self.caption.text = str(text or self._placeholder)
        self.caption.color = theme.color("text" if text else "muted")


class Chip(BoxLayout):
    """Estado con color, icono y texto."""

    def __init__(self, label, icon, key="pending"):
        super().__init__(size_hint=(None, None), height=dp(26), spacing=dp(6), padding=[dp(8), 0, dp(10), 0])
        paint(self, f"{key}_bg", None, 4)
        self.add_widget(_center(Icon(icon, 16, key, box=18)))
        text = Label(text=label, font_size=sp(13), font_name="RobotoMedium", color=theme.color(key),
                     size_hint=(None, 1))
        text.bind(texture_size=lambda w, size: setattr(w, "width", size[0]))
        self.add_widget(text)
        self.bind(minimum_width=self.setter("width"))


def _center(widget):
    widget.pos_hint = {"center_y": 0.5}
    return widget


class ListRow(Tappable):
    """Fila de lista; 'extra' va bajo el subtítulo y 'trailing' a la derecha."""

    def __init__(self, title, subtitle="", extra=None, on_press=None, trailing=None, leading=None, test_id=""):
        super().__init__(on_press, test_id or title, size_hint_y=None, spacing=dp(12),
                         padding=[dp(14), dp(10), dp(8), dp(10)])
        body = Stack(Text(title, 15), Text(subtitle, 13, "muted") if subtitle else None,
                     extra, gap=4, pos_hint={"center_y": 0.5})
        body.bind(height=lambda _w, height: setattr(self, "height", max(dp(64), height + dp(20))))
        if leading:
            self.add_widget(_center(leading))
        self.add_widget(body)
        if trailing:
            self.add_widget(_center(trailing))
        elif on_press:
            self.add_widget(_center(Icon("chevron-right", 22, "muted")))
        self.height = max(dp(64), body.height + dp(20))


def ListPanel(rows):
    """Filas separadas por una línea, dentro de un panel."""
    panel = Stack(gap=0, pad=1)
    paint(panel, "surface", "border", 8)
    for index, row in enumerate(rows):
        if index:
            panel.add_widget(Separator())
        panel.add_widget(row)
    return panel


class Separator(Widget):
    def __init__(self):
        super().__init__(size_hint_y=None, height=1)
        with self.canvas:
            Color(*theme.color("border"))
            line = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=lambda _w, pos: setattr(line, "pos", pos), size=lambda _w, size: setattr(line, "size", size))


def EmptyState(message, icon="test-tube"):
    holder = AnchorLayout(size_hint_y=None, height=dp(44))
    holder.add_widget(Icon(icon, 32, "muted"))
    return Panel(holder, Text(message, 14, "muted", halign="center"), pad=20)


def Heading(value):
    return Text(value, 16, weight="RobotoMedium")


def Details(pairs):
    """Lista de dato y valor."""
    rows = []
    for name, value in pairs:
        key = Text(name, 14, "muted", size_hint_x=0.36)
        content = Text(value if value not in (None, "") else "Sin dato", 14, halign="right", size_hint_x=0.64)
        rows.append(Row(key, content))
    return Panel(*rows, gap=10)


class Page(ScrollView):
    """Contenido desplazable de una pantalla."""

    def __init__(self, *children, gap=14):
        super().__init__(do_scroll_x=False, bar_width=dp(3))
        self.body = Stack(*children, gap=gap, pad=16)
        self.add_widget(self.body)

    def add(self, widget):
        self.body.add_widget(widget)
