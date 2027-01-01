"""Lista de resultados y detalle con la escala de cada valor."""

from h2olab.core.formats import fold_text, format_date, format_number
from h2olab.core.results import PARAMETER_STATES, describe_level, describe_limit, get_unit

from .. import reports, widgets
from ..charts import Gauge
from ..summary import IrcaSummary
from ..table import Action, ChipSpec, Column, Table, WidgetSpec
from .base import View


def _level(result):
    level = describe_level(result)
    return ChipSpec(level.label, level.icon, level.key)


def _irca(result):
    return "Sin calcular" if result.get("irca") is None else f"{format_number(result['irca'])} %"


COLUMNS = (
    Column("Muestra", lambda r: f"#{r['id_muestra']}", 64, 9),
    Column("Cliente", lambda r: r.get("NombreCompleto") or "Sin nombre", 140, 8),
    Column("Punto", lambda r: r.get("punto_muestreo") or "", 130, 2),
    Column("Analizada", lambda r: format_date(r.get("fecha_resultado")), 84, 4),
    Column("IRCA", _irca, 84, 7),
    Column("Nivel", _level, 140, 6),
)
_SEARCH_KEYS = ("documento", "id_muestra", "punto_muestreo", "NombreCompleto")


def delete_result(view, result, after):
    view.confirm_delete("¿Eliminar el resultado?",
                        f"Se eliminará el resultado de la muestra #{result['id_muestra']}. No se puede deshacer.",
                        f"result:{result['id_resultado']}",
                        lambda: view.ctx.api.delete_result(result["id_resultado"]), after)


class ResultsView(View):
    title = "Resultados"
    section = "results"

    def start(self):
        self.search = self.params.get("search", "")
        toolbar = self.build_page("Resultados")
        self.export_button = widgets.Button(toolbar, "Exportar a Excel",
                                            lambda: reports.export_results(self, self.export_button), icon="download")
        self.export_button.pack()
        self.load(self.ctx.api.list_results, self._show)

    def apply_search(self, text):
        self.search = self.params["search"] = text
        if self.loaded:
            self.table.show_page(0)
            self._render()

    def _show(self, results):
        self.results = results
        self.table = self.add(Table(self.page, COLUMNS, self._actions, "No hay resultados que coincidan."))
        self._render()

    def _render(self):
        needle = fold_text(self.search.strip())
        self.table.set_rows([r for r in self.results
                             if needle in fold_text(" ".join(str(r.get(key) or "") for key in _SEARCH_KEYS))])

    def _actions(self, result):
        result_id = result["id_resultado"]
        return [
            Action("view", "Ver resultado", "eye-outline",
                   lambda: self.window.navigate("result", result_id=result_id), show_label=True),
            Action("edit", "Editar resultado", "pencil-outline",
                   lambda: self.window.navigate("result_form", sample_id=result["id_muestra"], result_id=result_id)),
            Action("report", "Informe PDF", "file-document-outline",
                   lambda: reports.download_report(self, result_id)),
            Action("delete", "Eliminar resultado", "trash-can-outline", lambda: self.delete(result), "danger"),
        ]

    def delete(self, result):
        def forget():
            self.results = [r for r in self.results if r["id_resultado"] != result["id_resultado"]]
            self._render()

        delete_result(self, result, forget)


class ResultDetailView(View):
    title = "Resultado"
    section = "results"

    def start(self):
        self.result_id = self.params["result_id"]
        self.toolbar = self.build_page(self.title, back=lambda: self.window.navigate("results"))
        self.load(self._fetch, self._show)

    def _fetch(self):
        api = self.ctx.api
        result = api.get_result(self.result_id)
        sample = api.get_sample(result["id_muestra"])
        parameters = api.list_result_parameters()
        written = {p["nom_bd"]: str(result[p["nom_bd"]]).strip() for p in parameters
                   if str(result.get(p["nom_bd"]) or "").strip()}
        # "Cumple" lo decide el servidor, con la misma regla que al guardar
        preview = api.preview_irca(written) if written else None
        name = sample.get("NombreCompleto") or api.find_client_name(sample.get("documento"))
        return result, sample, name, parameters, (preview or {}).get("parametros", {})

    def _show(self, data):
        self.result, sample, name, parameters, states = data
        self.heading.configure(text=f"Resultado de la muestra #{self.result['id_muestra']}")
        self._build_tools()
        described = ", ".join(part for part in (name, sample.get("punto_muestreo")) if part)
        self.add(widgets.Text(self.page, f"{described}. Analizada el {format_date(self.result['fecha_resultado'])}.",
                              14, "muted"))
        self.summary = self.add(IrcaSummary(self.page))
        old = self.result.get("irca") is None
        message = "Resultado anterior a esta versión: no tiene IRCA calculado." if old else ""
        self.summary.show(self.result, message)
        self.table = self.add(Table(self.page, self._value_columns(states)))
        self.table.set_rows(parameters)

    def _build_tools(self):
        result_id, sample_id = self.result["id_resultado"], self.result["id_muestra"]
        self.report_button = widgets.Button(self.toolbar, "Informe PDF",
                                            lambda: reports.download_report(self, result_id, self.report_button),
                                            icon="file-document-outline")
        self.edit_button = widgets.Button(
            self.toolbar, "Editar",
            lambda: self.window.navigate("result_form", sample_id=sample_id, result_id=result_id),
            icon="pencil-outline")
        self.delete_button = widgets.Button(
            self.toolbar, "Eliminar",
            lambda: delete_result(self, self.result, lambda: self.window.navigate("results")),
            "danger", "trash-can-outline")
        for button in (self.report_button, self.edit_button, self.delete_button):
            button.pack(side="left", padx=(8, 0))

    def _value_columns(self, states):
        def value(parameter):
            text = str(self.result.get(parameter["nom_bd"]) or "").strip()
            return f"{format_number(text)} {get_unit(parameter)}".strip() if text else "Sin medir"

        def gauge(parameter):
            key = parameter["nom_bd"]
            status = (states.get(key) or {}).get("estado")
            return WidgetSpec(lambda parent, background: Gauge(parent, parameter, self.result.get(key) or "", status))

        def status(parameter):
            found = PARAMETER_STATES.get((states.get(parameter["nom_bd"]) or {}).get("estado"))
            return ChipSpec(*found) if found else ""

        return (Column("Parámetro", lambda p: p["Nom_parametro"], 150, 9),
                Column("Valor", value, 100, 8),
                Column("Aceptable", describe_limit, 110, 5),
                Column("Escala", gauge, 130, 3),
                Column("Estado", status, 90, 7))
