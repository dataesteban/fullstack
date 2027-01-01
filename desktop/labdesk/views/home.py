"""Inicio: tablero de muestras pendientes, con resultado y no aptas."""

import customtkinter as ctk

from h2olab.core import roles, samples
from h2olab.core.formats import format_date, format_number
from h2olab.core.results import describe_level

from .. import theme, widgets
from ..table import Action, ChipSpec, Column, Table
from .base import View

PREVIEW_ROWS = 6
_TILES = (
    (samples.FILTER_PENDING, "Pendientes", "clock-outline", "pending", "Muestras sin resultado"),
    (samples.FILTER_WITH_RESULT, "Con resultado", "clipboard-check-outline", "pending", "Analizadas"),
    (samples.FILTER_UNSUITABLE, "No aptas", "alert-octagon-outline", "high", "Requieren aviso al cliente"),
)
# Por debajo de este ancho las tarjetas van una bajo otra: en fila cortarían su texto
STACKED_TILES_WIDTH = 840
# Ancho a partir del cual las dos listas van una al lado de la otra
TWO_COLUMNS_WIDTH = 1000


class Tile(widgets.Panel):
    """Una cifra del tablero; abre su lista filtrada."""

    def __init__(self, parent, count, label, icon, tone, note, command):
        super().__init__(parent)
        self.count = count
        self.number = ctk.CTkLabel(self, text=str(count), font=theme.font(44, "light"), text_color=theme.color("text"))
        self.number.grid(row=0, column=0, rowspan=2, padx=(16, 12), pady=10)
        widgets.Chip(self, label, icon, tone).grid(row=0, column=1, sticky="sw", pady=(10, 0))
        widgets.Text(self, note, 13, "muted", wrap=False).grid(row=1, column=1, sticky="nw")
        self.columnconfigure(1, weight=1)
        self.open_button = widgets.IconButton(self, "chevron-right", f"Ver {label.lower()}", command)
        self.open_button.grid(row=0, column=2, rowspan=2, padx=8)
        for widget in (self, self.number):
            widget.bind("<Button-1>", lambda _e: command(), add="+")


def _arrange(widgets_in_order, columns, group):
    """Reparte en columnas iguales, de izquierda a derecha y luego hacia abajo."""
    parent = widgets_in_order[0].master
    for column in range(len(widgets_in_order)):
        used = column < columns
        parent.columnconfigure(column, weight=int(used), uniform=group if used else "")
    for index, widget in enumerate(widgets_in_order):
        column = index % columns
        widget.grid(row=index // columns, column=column, sticky="new", padx=(8 if column else 0, 0), pady=(0, 8))


class HomeView(View):
    title = "Inicio"
    section = "home"

    def start(self):
        toolbar = self.build_page("Inicio")
        if roles.is_admin(self.ctx.user):
            self.new_button = widgets.Button(toolbar, "Registrar muestra",
                                             lambda: self.window.navigate("sample_form"), "primary", "plus")
            self.new_button.pack()
        self.load(lambda: samples.load_overview(self.ctx.api), self._show)

    def apply_search(self, text):
        if text.strip():
            self.window.navigate("samples", search=text)
            self.window.after_idle(self.window.shell.search.focus_set)

    def _show(self, overview):
        row = self.add(ctk.CTkFrame(self.page, fg_color="transparent"))
        self.tiles = {}
        for state, label, icon, tone, note in _TILES:
            self.tiles[state] = Tile(row, len(samples.filter_samples(overview, state)), label, icon, tone, note,
                                     lambda state=state: self.window.navigate("samples", filter=state))
        lists = self.add(ctk.CTkFrame(self.page, fg_color="transparent"))
        pending = samples.filter_samples(overview, samples.FILTER_PENDING)[::-1]
        unsuitable = samples.filter_samples(overview, samples.FILTER_UNSUITABLE)
        self.pending_table = self._build_list(lists, "Por analizar, la más antigua primero", pending,
                                              self._pending_columns(), self._register_action,
                                              "No hay muestras pendientes.")
        self.unsuitable_table = self._build_list(lists, "Aguas no aptas recientes", unsuitable,
                                                 self._unsuitable_columns(), self._view_action,
                                                 "Ninguna muestra analizada es no apta.")
        self._layout = None
        self.reflow_now()

    def reflow(self, width):
        layout = width < STACKED_TILES_WIDTH, width >= TWO_COLUMNS_WIDTH
        if layout == self._layout:
            return
        self._layout = layout
        stacked, side_by_side = layout
        _arrange(list(self.tiles.values()), 1 if stacked else len(self.tiles), "tile")
        _arrange([self.pending_table.master, self.unsuitable_table.master], 2 if side_by_side else 1, "list")

    def _build_list(self, parent, title, rows, columns, action, empty):
        box = ctk.CTkFrame(parent, fg_color="transparent")
        widgets.Text(box, title, 16, weight="medium", wrap=False).pack(fill="x", pady=(0, 4))
        table = Table(box, columns, action, empty)
        table.pack(fill="x")
        table.set_rows(rows[:PREVIEW_ROWS])
        return table

    def _pending_columns(self):
        return (Column("Muestra", lambda s: f"#{s['id_muestra']}", 60, 9),
                Column("Cliente", lambda s: s.get("NombreCompleto") or "Sin nombre", 130, 8),
                Column("Muestreo", lambda s: format_date(s.get("fecha_muestreo")), 84, 3))

    def _unsuitable_columns(self):
        def level(sample):
            found = describe_level(sample["result"])
            return ChipSpec(found.label, found.icon, found.key)

        return (Column("Muestra", lambda s: f"#{s['id_muestra']}", 60, 9),
                Column("Cliente", lambda s: s.get("NombreCompleto") or "Sin nombre", 110, 4),
                Column("IRCA", lambda s: f"{format_number(s['result'].get('irca'))} %", 60, 8),
                Column("Nivel", level, 110, 3))

    def _register_action(self, sample):
        return [Action("register", "Registrar resultado", "clipboard-check-outline",
                       lambda: self.window.navigate("result_form", sample_id=sample["id_muestra"]))]

    def _view_action(self, sample):
        return [Action("view", "Ver resultado", "eye-outline",
                       lambda: self.window.navigate("result", result_id=sample["result"]["id_resultado"]))]
