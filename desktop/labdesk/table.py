"""Tabla con acciones por fila, hecha con widgets de tkinter para que pintar 20 filas sea inmediato."""

import tkinter
from collections import namedtuple

import customtkinter as ctk

from . import theme, widgets

PAGE_SIZE = 20
# value(row) da texto, ChipSpec o WidgetSpec; las columnas de menor priority se ocultan primero al estrechar
Column = namedtuple("Column", "title value width priority align", defaults=(120, 9, "w"))
ChipSpec = namedtuple("ChipSpec", "label icon tone")
# factory(parent, background) crea un widget propio de la celda
WidgetSpec = namedtuple("WidgetSpec", "factory")
Action = namedtuple("Action", "key label icon command tone show_label", defaults=("text", False))

_CELL_PADDING = 16
_ACTION_WIDTH = 36
_TEXT_ACTION_WIDTH = 128


class RowAction(tkinter.Frame):
    """Botón liviano de fila: se llega con Tab y responde a clic, Enter y espacio."""

    def __init__(self, parent, action):
        super().__init__(parent, bg=theme.current("surface"), takefocus=True, cursor="hand2",
                         highlightthickness=2, highlightbackground=theme.current("surface"),
                         highlightcolor=theme.current("accent"))
        self.key = action.key
        self._command = action.command
        tone = theme.current(action.tone)
        parts = [tkinter.Label(self, text=theme.glyph(action.icon), font=theme.tk_icon_font(parent),
                               bg=theme.current("surface"), fg=tone)]
        if action.show_label:
            self.configure(highlightbackground=theme.current("field_border"))
            parts.append(tkinter.Label(self, text=action.label, font=theme.tk_font(parent, 13, "medium"),
                                       bg=theme.current("surface"), fg=theme.current("text")))
        else:
            widgets.Tooltip(self, action.label)
        for part in parts:
            part.pack(side="left", padx=4, pady=3)
        for widget in [self] + parts:
            widget.bind("<ButtonRelease-1>", lambda _e: self.press(), add="+")
            widget.bind("<Enter>", lambda _e: self._paint("surface2"), add="+")
            widget.bind("<Leave>", lambda _e: self._paint("surface"), add="+")
        self.bind("<Return>", lambda _e: self.press())
        self.bind("<space>", lambda _e: self.press())

    def press(self):
        self._command()

    def _paint(self, token):
        if not self.winfo_exists():
            return
        self.configure(bg=theme.current(token))
        for part in self.winfo_children():
            part.configure(bg=theme.current(token))


class Table(widgets.Panel):
    def __init__(self, parent, columns, actions=None, empty_text="No hay registros."):
        super().__init__(parent)
        self._columns = columns
        self._actions = actions
        self._empty_text = empty_text
        self._rows = []
        self._page = 0
        self._visible = list(columns)
        self._available = 0
        # Botones por fila: {clave_de_fila: {acción: botón}}
        self.row_actions = {}
        self._body = tkinter.Frame(self, highlightthickness=0)
        self._body.pack(fill="x", padx=2, pady=(2, 0))
        self._pager = ctk.CTkFrame(self, fg_color="transparent", height=1)
        self._body.bind("<Configure>", self._on_resize)
        theme.watch_theme(self._body, self._render)

    def set_rows(self, rows):
        self._rows = list(rows)
        self._page = min(self._page, max(0, self._count_pages() - 1))
        self._render()

    def show_page(self, page):
        self._page = max(0, min(page, self._count_pages() - 1))
        self._render()

    def get_cell_texts(self):
        """Textos visibles, fila por fila."""
        rows = {}
        for widget in self._body.grid_slaves():
            info = widget.grid_info()
            if isinstance(widget, tkinter.Label):
                rows.setdefault(int(info["row"]), {})[int(info["column"])] = widget.cget("text")
        return [[cells[column] for column in sorted(cells)] for _row, cells in sorted(rows.items())][1:]

    def _count_pages(self):
        return max(1, -(-len(self._rows) // PAGE_SIZE))

    def _on_resize(self, event):
        available = int(event.width / theme.get_scale(self))
        if abs(available - self._available) < 8:
            return
        self._available = available
        if self._choose_columns() != self._visible:
            self._render()

    def _measure_actions(self):
        if not self._actions or not self._rows:
            return 0
        actions = self._actions(self._rows[0])
        return max(1, sum(_TEXT_ACTION_WIDTH if a.show_label else _ACTION_WIDTH for a in actions))

    def _choose_columns(self):
        """Las columnas que caben, quitando primero las de menor prioridad."""
        visible = list(self._columns)
        if not self._available:
            return visible
        free = self._available - self._measure_actions()
        while len(visible) > 2 and sum(column.width + _CELL_PADDING for column in visible) > free:
            visible.remove(min(visible, key=lambda column: column.priority))
        return visible

    def _render(self):
        """Redibuja; si el foco estaba en una acción, vuelve a la misma."""
        focused = self._find_focused_action()
        self._redraw()
        if focused is not None:
            button = self.row_actions.get(focused[0], {}).get(focused[1])
            if button is not None:
                button.focus_set()

    def _find_focused_action(self):
        current = self._body.focus_get()
        return next(((key, name) for key, buttons in self.row_actions.items()
                     for name, button in buttons.items() if button is current), None)

    def _redraw(self):
        for child in self._body.winfo_children():
            child.destroy()
        for child in self._pager.winfo_children():
            child.destroy()
        self._pager.pack_forget()
        self.row_actions = {}
        self._visible = self._choose_columns()
        background = theme.current("surface")
        self._body.configure(bg=background)
        columns, rows = self._body.grid_size()
        for index in range(max(columns, len(self._columns) + 1)):
            self._body.columnconfigure(index, weight=0, minsize=0)
        self._body.pack_propagate(True)
        if not self._rows:
            tkinter.Label(self._body, text=self._empty_text, bg=background, fg=theme.current("muted"),
                          font=theme.tk_font(self, 14), pady=24).pack()
            return
        self._draw_header()
        first = self._page * PAGE_SIZE
        for offset, row in enumerate(self._rows[first:first + PAGE_SIZE]):
            self._draw_row(2 + offset * 2, row)
        if self._count_pages() > 1:
            self._draw_pager()
            self._pager.pack(fill="x", padx=8, pady=(0, 4))

    def _draw_header(self):
        for index, column in enumerate(self._visible):
            self._body.columnconfigure(index, weight=column.width)
            tkinter.Label(self._body, text=column.title, anchor=column.align, bg=theme.current("surface"),
                          fg=theme.current("muted"), font=theme.tk_font(self, 13, "medium")
                          ).grid(row=0, column=index, sticky="ew", padx=8, pady=6)
        self._draw_line(1)

    def _draw_line(self, row):
        span = len(self._visible) + bool(self._actions)
        tkinter.Frame(self._body, height=1, bg=theme.current("border")).grid(
            row=row, column=0, columnspan=span, sticky="ew")

    def _draw_row(self, line, row):
        for index, column in enumerate(self._visible):
            self._draw_cell(line, index, column, column.value(row))
        if self._actions:
            cell = tkinter.Frame(self._body, bg=theme.current("surface"))
            cell.grid(row=line, column=len(self._visible), sticky="e", padx=6, pady=2)
            buttons = {}
            for action in self._actions(row):
                buttons[action.key] = RowAction(cell, action)
                buttons[action.key].pack(side="left", padx=1)
            self.row_actions[_identify(row)] = buttons
        self._draw_line(line + 1)

    def _draw_cell(self, line, index, column, value):
        background = theme.current("surface")
        if isinstance(value, WidgetSpec):
            value.factory(self._body, background).grid(row=line, column=index, sticky="ew", padx=8, pady=4)
            return
        options = {"text": str(value), "fg": theme.current("text"), "bg": background,
                   "font": theme.tk_font(self, 14), "anchor": column.align, "justify": "left"}
        sticky = "ew"
        if isinstance(value, ChipSpec):
            options.update(text=f" {value.label} ", fg=theme.current(value.tone),
                           bg=theme.current(f"{value.tone}_bg"), font=theme.tk_font(self, 13, "medium"))
            sticky = column.align if column.align in ("w", "e") else ""
        else:
            options["wraplength"] = round(column.width * 1.5 * theme.get_scale(self))
        label = tkinter.Label(self._body, **options)
        label.grid(row=line, column=index, sticky=sticky, padx=8, pady=6)

    def _draw_pager(self):
        first = self._page * PAGE_SIZE
        summary = f"{first + 1} a {min(first + PAGE_SIZE, len(self._rows))} de {len(self._rows)}"
        widgets.Text(self._pager, summary, 13, "muted", wrap=False).pack(side="left", padx=4)
        for icon, label, step in (("chevron-right", "Página siguiente", 1), ("chevron-left", "Página anterior", -1)):
            button = widgets.IconButton(self._pager, icon, label,
                                        lambda step=step: self.show_page(self._page + step), size=30)
            button.pack(side="right")
            if not 0 <= self._page + step < self._count_pages():
                button.configure(state="disabled")


def _identify(row):
    for key in ("id_resultado", "id_muestra", "idCliente", "id_encargado", "id_parametro", "id"):
        if key in row:
            return row[key]
    return id(row)
