"""Lista de muestras con filtros por estado."""

import customtkinter as ctk

from h2olab.core import roles, samples
from h2olab.core.formats import format_date
from h2olab.core.results import describe_level

from .. import theme, widgets
from ..table import Action, ChipSpec, Column, Table
from .base import View

COLUMNS = (
    Column("Muestra", lambda s: f"#{s['id_muestra']}", 64, 9),
    Column("Cliente", lambda s: s.get("NombreCompleto") or "Sin nombre", 140, 8),
    Column("Documento", lambda s: s.get("documento"), 96, 2),
    Column("Punto", lambda s: s.get("punto_muestreo"), 130, 3),
    Column("Municipio", lambda s: s.get("CiuNombre") or "", 100, 1),
    Column("Muestreo", lambda s: format_date(s.get("fecha_muestreo")), 84, 4),
    Column("Nivel", lambda s: ChipSpec(*(lambda level: (level.label, level.icon, level.key))(
        describe_level(s["result"]))), 130, 7),
)


class SamplesView(View):
    title = "Muestras"
    section = "samples"

    def start(self):
        self.state = self.params.get("filter", samples.FILTER_ALL)
        self.search = self.params.get("search", "")
        toolbar = self.build_page("Muestras")
        if roles.is_admin(self.ctx.user):
            self.new_button = widgets.Button(toolbar, "Registrar muestra",
                                             lambda: self.window.navigate("sample_form"), "primary", "plus")
            self.new_button.pack()
        labels = dict(samples.FILTERS)
        self.filters = ctk.CTkSegmentedButton(
            self.page, values=list(labels.values()), command=self._choose_filter, font=theme.font(14),
            fg_color=theme.color("surface2"), unselected_color=theme.color("surface2"),
            unselected_hover_color=theme.color("border"), selected_color=theme.color("accent_fill"),
            selected_hover_color=theme.color("accent_hover"), text_color=theme.color("text"), height=34)
        self.filters.set(labels[self.state])
        self._paint_filters()
        self.add(self.filters, fill="none", anchor="w")
        self.load(lambda: samples.load_overview(self.ctx.api), self._show)

    def apply_search(self, text):
        self.search = self.params["search"] = text
        if self.loaded:
            self.table.show_page(0)
            self._render()

    def _show(self, overview):
        self.overview = overview
        self.table = self.add(Table(self.page, COLUMNS, self._actions, "No hay muestras que coincidan."))
        self._render()

    def _render(self):
        self.table.set_rows(samples.filter_samples(self.overview, self.state, self.search))

    def _choose_filter(self, label):
        self.state = next(state for state, name in samples.FILTERS if name == label)
        self.params["filter"] = self.state
        self._paint_filters()
        if self.loaded:
            self.table.show_page(0)
            self._render()

    def _paint_filters(self):
        """El texto del filtro elegido va en blanco sobre el azul."""
        for name, button in self.filters._buttons_dict.items():
            chosen = name == self.filters.get()
            button.configure(text_color=theme.color("on_accent" if chosen else "text"))
            widgets.make_focusable(button, button.invoke)

    def _actions(self, sample):
        sample_id = sample["id_muestra"]
        result = sample["result"]
        if result:
            main = Action("view", "Ver resultado", "eye-outline",
                          lambda: self.window.navigate("result", result_id=result["id_resultado"]))
        else:
            main = Action("register", "Registrar resultado", "clipboard-check-outline",
                          lambda: self.window.navigate("result_form", sample_id=sample_id))
        actions = [main, Action("edit", f"Editar muestra {sample_id}", "pencil-outline",
                                lambda: self.window.navigate("sample_form", sample_id=sample_id))]
        if roles.is_admin(self.ctx.user):
            actions.append(Action("delete", f"Eliminar muestra {sample_id}", "trash-can-outline",
                                  lambda: self.delete(sample_id), "danger"))
        return actions

    def delete(self, sample_id):
        def forget():
            self.overview = [s for s in self.overview if s["id_muestra"] != sample_id]
            self._render()

        self.confirm_delete("¿Eliminar la muestra?", f"Se eliminará la muestra #{sample_id}. No se puede deshacer.",
                            f"sample:{sample_id}", lambda: self.ctx.api.delete_sample(sample_id), forget)
