"""Lista y detalle de resultados, y exportación a Excel."""

import logging
from datetime import datetime

from kivy.metrics import sp
from kivy.uix.label import Label

from ...core import notices
from ...core.formats import fold_text, format_date, format_number
from ...core.results import (PARAMETER_STATES, describe_level, describe_limit,
                             describe_verdict, get_unit)
from ...device import files
from .. import theme, widgets
from ..gauges import Gauge, Ruler
from .base import Screen, fill_list

logger = logging.getLogger("h2olab")


class ResultListScreen(Screen):
    title = "Resultados"
    tab = "results"

    def list_actions(self):
        return [("download", self.export, "export")]

    def on_enter(self):
        self.load(self.ctx.api.list_results, self._show)

    def _show(self, rows):
        self._rows = rows
        self.page.add(widgets.TextField("Buscar cliente, punto, documento o muestra",
                                        self.params.get("search", ""), on_change=self._search,
                                        test_id="search"))
        self.list = widgets.Stack(gap=10)
        self.page.add(self.list)
        self._draw()

    def _search(self, text):
        self.params["search"] = text
        self.schedule_search(self._draw)

    def _draw(self):
        needle = fold_text(self.params.get("search", "").strip())
        keys = ("documento", "id_muestra", "punto_muestreo", "NombreCompleto")
        found = [row for row in self._rows
                 if needle in fold_text(" ".join(str(row.get(key) or "") for key in keys))]
        fill_list(self.list, found, self._make_row, "No hay resultados que coincidan.")

    def _make_row(self, result):
        level = describe_level(result)
        irca = "" if result.get("irca") is None else f", IRCA {format_number(result['irca'])} %"
        name = result.get("NombreCompleto") or f"Documento {result.get('documento')}"
        return widgets.ListRow(
            f"#{result['id_muestra']} {name}", f"{format_date(result.get('fecha_resultado'))}{irca}",
            widgets.Chip(level.label, level.icon, level.key),
            lambda: self.ctx.nav.open("result", result_id=result["id_resultado"]),
            test_id=f"result-{result['id_resultado']}")

    def export(self):
        self.ctx.notifier.succeed("Preparando el archivo de Excel...")
        self.submit("export", self.ctx.api.export_results, lambda _content: None, committed=self._save_export)

    def _save_export(self, content):
        # Se guarda en el hilo de la interfaz: en Android las clases de la app no se ven desde otros hilos
        try:
            saved = files.save_export(content, f"Resultados-{datetime.now():%Y%m%d-%H%M}.xlsx")
        except Exception:  # disco lleno o una excepción de Java al escribir
            logger.exception("No se pudo guardar el Excel")
            self.ctx.notifier.show(notices.Notice(notices.RULE, "No fue posible guardar el archivo."))
            return
        self.ctx.notifier.succeed(f"Excel guardado en {saved.location}")
        if saved.uri is not None:
            self.confirm("Excel guardado", f"Quedó en {saved.location}.", "Compartir",
                         lambda: self._share(saved))

    def _share(self, saved):
        try:
            files.share(saved)
        except Exception:  # sin una app que reciba el archivo, Android lanza una excepción de Java
            self.ctx.notifier.show(notices.Notice(notices.RULE, "No fue posible compartir el archivo."))


def build_reading(irca, size=56):
    """El IRCA en grande, o una raya si no hay."""
    text = "—" if irca is None else format_number(irca)
    label = Label(text=f"[size={int(sp(size))}]{text}[/size] % IRCA", markup=True, font_name="RobotoLight",
                  font_size=sp(14), color=theme.color("text"), size_hint=(None, None))
    label.bind(texture_size=lambda w, texture: setattr(w, "size", texture))
    return label


class ResultDetailScreen(Screen):
    tab = "results"
    has_back = True
    title = "Resultado"

    def on_enter(self):
        self.load(self._fetch, self._show)

    def _fetch(self):
        api = self.ctx.api
        result = api.get_result(self.params["result_id"])
        sample = api.get_sample(result["id_muestra"])
        parameters = api.list_result_parameters()
        measured = {p["nom_bd"]: str(result.get(p["nom_bd"]) or "") for p in parameters}
        preview = api.preview_irca({key: value for key, value in measured.items() if value})
        states = (preview or {}).get("parametros", {})
        return result, sample, parameters, states

    def _show(self, data):
        result, sample, parameters, states = data
        name = sample.get("NombreCompleto") or f"Documento {sample.get('documento')}"
        self.page.add(widgets.Text(f"{name}, {sample.get('punto_muestreo')}", 14, "muted"))
        level = describe_level(result)
        self.page.add(widgets.Panel(
            build_reading(result.get("irca")), widgets.Chip(level.label, level.icon, level.key),
            widgets.Text(describe_verdict(result), 18, weight="RobotoMedium"), Ruler(result.get("irca")),
            gap=10, pad=16))
        self.page.add(widgets.Text(f"Fecha del resultado: {format_date(result.get('fecha_resultado'))}", 13, "muted"))
        for alert in result.get("alertas", []):
            self.page.add(widgets.Panel(widgets.Text(alert, 14, "medium"), fill="medium_bg", border="medium"))
        self.page.add(widgets.Heading("Valores medidos"))
        self.page.add(widgets.ListPanel([
            _build_measure_row(parameter, result.get(parameter["nom_bd"]), states.get(parameter["nom_bd"]))
            for parameter in parameters]))
        self._add_actions(result)

    def _add_actions(self, result):
        result_id, sample_id = result["id_resultado"], result["id_muestra"]
        self.page.add(widgets.ThemedButton(
            "Editar resultado",
            lambda: self.ctx.nav.open("result_form", sample_id=sample_id, result_id=result_id),
            "pencil-outline", test_id="edit-result"))
        self.page.add(widgets.ThemedButton("Ver la muestra", lambda: self.ctx.nav.open("sample", sample_id=sample_id),
                                     "test-tube", test_id="view-sample"))
        button = widgets.ThemedButton("Eliminar resultado", lambda: self._delete(result_id, button),
                                      "trash-can-outline", "danger", "delete-result")
        self.page.add(button)
        self.follow(f"delete-result-{result_id}", lambda _result: self.ctx.nav.drop("result_id", result_id),
                    button=button, busy_text="Eliminando...")

    def _delete(self, result_id, button):
        self.confirm_delete(
            "¿Eliminar el resultado?", "La muestra volverá a quedar pendiente. No se puede deshacer.",
            f"delete-result-{result_id}", lambda: self.ctx.api.delete_result(result_id),
            lambda: self.ctx.nav.drop("result_id", result_id), button=button)


def _build_measure_row(parameter, value, state):
    text = str(value or "")
    measured = f"{format_number(text)} {get_unit(parameter)}".strip() if text else "No analizado"
    name = widgets.Stack(widgets.Text(parameter["Nom_parametro"], 15),
                         widgets.Text(f"Aceptable: {describe_limit(parameter)}", 12, "muted"), gap=2)
    values = widgets.Stack(widgets.Text(measured, 15, halign="right"), gap=2, size_hint_x=0.7)
    status = (state or {}).get("estado")
    if status in PARAMETER_STATES:
        chip = widgets.Chip(*PARAMETER_STATES[status])
        chip.pos_hint = {"right": 1}
        values.add_widget(chip)
    return widgets.Stack(widgets.Row(name, values), Gauge(parameter, text, status), gap=6, pad=12)
