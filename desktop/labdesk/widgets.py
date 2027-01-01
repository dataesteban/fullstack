"""Componentes de docs/diseno sobre customtkinter."""

import tkinter

import customtkinter as ctk

from . import theme

# (fondo, fondo al pasar, texto, borde)
_BUTTON_KINDS = {
    "primary": ("accent_fill", "accent_hover", "on_accent", "accent_fill"),
    "default": ("surface", "surface2", "text", "field_border"),
    "danger": ("surface", "high_bg", "danger", "field_border"),
    "ghost": (None, "surface2", "text", None),
    "topbar": (None, "topfield", "on_topbar", None),
}
_TOOLTIP_DELAY_MS = 450


def make_focusable(widget, activate):
    """customtkinter no deja llegar a sus botones con Tab: se agrega foco, anillo y teclas."""
    tkinter.Frame.configure(widget, takefocus=True)
    border = widget.cget("border_width"), widget.cget("border_color")

    def show_ring(focused):
        widget.configure(border_width=2 if focused else border[0],
                         border_color=theme.color("accent") if focused else border[1])

    for event, handler in (("<FocusIn>", lambda _e: show_ring(True)), ("<FocusOut>", lambda _e: show_ring(False)),
                           ("<Return>", lambda _e: activate()), ("<space>", lambda _e: activate())):
        tkinter.Misc.bind(widget, event, handler, add="+")


class Button(ctk.CTkButton):
    def __init__(self, parent, text, command, kind="default", icon=None, width=0, height=36, **options):
        fill, hover, tone, border = _BUTTON_KINDS[kind]
        transparent = "transparent"
        super().__init__(
            parent, text=text, command=command, height=height, corner_radius=6,
            width=width or (height if not text else 90),
            fg_color=theme.color(fill) if fill else transparent, hover_color=theme.color(hover),
            text_color=theme.color(tone), border_width=1 if border else 0,
            border_color=theme.color(border) if border else theme.color("surface"),
            image=theme.icon_image(icon, tone) if icon else None,
            font=theme.font(14, "medium"), **options)
        make_focusable(self, self.press)

    # CTkButton enfoca su etiqueta interna, que no tiene anillo ni responde a Enter
    def focus_set(self):
        tkinter.Misc.focus_set(self)

    focus = focus_set

    def focus_force(self):
        tkinter.Misc.focus_force(self)

    def press(self):
        if self.cget("state") != "disabled":
            self.invoke()


class Tooltip:
    """Nombre de un botón de solo icono, al dejar el puntero o el foco encima."""

    def __init__(self, widget, text):
        self._widget = widget
        self._text = text
        self._pending = None
        self._bubble = None
        for event in ("<Enter>", "<Leave>", "<Button-1>", "<Destroy>"):
            widget.bind(event, self._schedule if event == "<Enter>" else self._hide, add="+")
        # El foco se escucha solo en el widget: el bind de customtkinter llega también a su lienzo y
        # tkinter lo vuelve una segunda parada de Tab
        tkinter.Misc.bind(widget, "<FocusIn>", self._schedule, add="+")
        tkinter.Misc.bind(widget, "<FocusOut>", self._hide, add="+")

    def _schedule(self, _event):
        self._hide()
        self._pending = self._widget.after(_TOOLTIP_DELAY_MS, self._show)

    def _show(self):
        self._pending = None
        window = self._widget.winfo_toplevel()
        self._bubble = tkinter.Label(window, text=self._text, bg=theme.current("text"), fg=theme.current("surface"),
                                     font=theme.tk_font(window, 12), padx=8, pady=3)
        x = self._widget.winfo_rootx() - window.winfo_rootx() + self._widget.winfo_width() // 2
        y = self._widget.winfo_rooty() - window.winfo_rooty() + self._widget.winfo_height() + 4
        anchor = "ne" if x > window.winfo_width() - 90 else "n"
        self._bubble.place(x=x, y=y, anchor=anchor, bordermode="outside")
        self._bubble.lift()

    def _hide(self, _event=None):
        if self._pending:
            self._widget.after_cancel(self._pending)
            self._pending = None
        if self._bubble:
            self._bubble.destroy()
            self._bubble = None


class IconButton(Button):
    def __init__(self, parent, icon, label, command, kind="ghost", size=34):
        super().__init__(parent, "", command, kind=kind, icon=icon, width=size, height=size)
        self.label = label
        Tooltip(self, label)


class Text(ctk.CTkLabel):
    """Texto que se ajusta al ancho disponible."""

    def __init__(self, parent, text, size=14, tone="text", weight="regular", wrap=True, **options):
        options.setdefault("anchor", "w")
        super().__init__(parent, text=text, font=theme.font(size, weight), text_color=theme.color(tone),
                         justify="left", height=round(size * 1.4), **options)
        if wrap:
            # Solo el marco: CTkLabel.bind escucha también la etiqueta interna, cuyo ancho depende del
            # propio ajuste, y las dos medidas se alternan sin fin
            tkinter.Misc.bind(self, "<Configure>", self._fit, add="+")

    def _fit(self, event):
        # Con 1 px el widget todavía no tiene su lugar
        if event.width <= 1:
            return
        width = max(80, int(event.width / theme.get_scale(self)) - 4)
        if abs(width - self.cget("wraplength")) > 3:
            self.configure(wraplength=width)


class Panel(ctk.CTkFrame):
    def __init__(self, parent, **options):
        super().__init__(parent, fg_color=theme.color("surface"), border_width=1,
                         border_color=theme.color("border"), corner_radius=8, **options)


class Chip(ctk.CTkFrame):
    """Etiqueta de nivel o estado: siempre color, icono y texto."""

    def __init__(self, parent, label, icon, tone):
        super().__init__(parent, fg_color=theme.color(f"{tone}_bg"), corner_radius=4)
        ctk.CTkLabel(self, text=f" {label}", image=theme.icon_image(icon, tone, 16), compound="left",
                     font=theme.font(13, "medium"), text_color=theme.color(tone), height=22).pack(padx=8, pady=1)


class Field(ctk.CTkFrame):
    """Etiqueta encima, campo y error del campo debajo."""

    def __init__(self, parent, label, value="", on_change=None, readonly=False, password=False, hint="",
                 justify="left", width=140):
        super().__init__(parent, fg_color="transparent")
        self.label = label
        self.columnconfigure(0, weight=1)
        self.title_label = Text(self, label, 13, "muted", wrap=False)
        self.title_label.grid(row=0, column=0, sticky="ew")
        self._variable = tkinter.StringVar(self, value=str(value if value is not None else ""))
        self.entry = ctk.CTkEntry(
            self, textvariable=self._variable, height=36, width=width, corner_radius=6, border_width=1,
            fg_color=theme.color("surface2" if readonly else "surface"), border_color=theme.color("field_border"),
            text_color=theme.color("text"), font=theme.font(14), show="•" if password else "", justify=justify)
        self.entry.grid(row=1, column=0, sticky="ew")
        self._hint = hint
        self.note = Text(self, hint, 12, "muted")
        self.note.grid(row=2, column=0, sticky="ew")
        if not hint:
            self.note.grid_remove()
        if readonly:
            self.entry.configure(state="readonly")
        self.entry.bind("<FocusIn>", lambda _e: self.entry.configure(border_color=theme.color("accent")), add="+")
        self.entry.bind("<FocusOut>", lambda _e: self._paint_border(), add="+")
        self._error = ""
        if on_change:
            self._variable.trace_add("write", lambda *_: on_change(self.get()))

    def get(self):
        return self._variable.get()

    def set(self, value):
        self._variable.set(str(value))

    def focus(self):
        self.entry.focus_set()

    @property
    def error(self):
        return self._error

    def set_error(self, message):
        self._error = message
        self._paint_border()
        self.set_note(message or self._hint, "danger" if message else "muted")

    def set_note(self, message, tone="muted"):
        self.note.configure(text=message, text_color=theme.color(tone))
        if message:
            self.note.grid()
        else:
            self.note.grid_remove()

    def _paint_border(self):
        self.entry.configure(border_color=theme.color("danger" if self._error else "field_border"))


class SelectField(ctk.CTkFrame):
    """Lista de opciones con buscador; sirve igual para 3 opciones que para 125 municipios."""

    def __init__(self, parent, label, options, value, on_change, open_list, placeholder="Elegir"):
        super().__init__(parent, fg_color="transparent")
        self.label = label
        self.columnconfigure(0, weight=1)
        self._choices = list(options)
        self._value = value
        self._on_change = on_change
        self._open_list = open_list
        self._placeholder = placeholder
        Text(self, label, 13, "muted", wrap=False).grid(row=0, column=0, sticky="ew")
        self.button = Button(self, "", self.open, width=140, compound="right", anchor="w")
        self.button.configure(image=theme.icon_image("menu-down", "muted"), font=theme.font(14))
        self.button.grid(row=1, column=0, sticky="ew")
        self.note = Text(self, "", 12, "danger")
        self.note.grid(row=2, column=0, sticky="ew")
        self.note.grid_remove()
        self.error = ""
        self._show_caption()

    def get(self):
        return self._value

    def set_options(self, options, value=None):
        self._choices = list(options)
        self._value = value
        self._show_caption()

    def set(self, value):
        self._value = value
        self._show_caption()

    def open(self):
        if self._choices:
            self._open_list(self.label, self._choices, self._value, self._pick)

    def focus(self):
        self.button.focus_set()

    def set_error(self, message):
        self.error = message
        self.note.configure(text=message)
        self.button.configure(border_color=theme.color("danger" if message else "field_border"))
        if message:
            self.note.grid()
        else:
            self.note.grid_remove()

    def _pick(self, value):
        self.set(value)
        self.set_error("")
        self._on_change(value)
        self.button.focus_set()

    def _show_caption(self):
        caption = next((text for key, text in self._choices if str(key) == str(self._value)), self._placeholder)
        self.button.configure(text=caption)
