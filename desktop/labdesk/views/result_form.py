"""Registro y edición de un resultado, con el IRCA que calcula el servidor mientras se escribe."""

from datetime import date

import customtkinter as ctk

from h2olab.core import notices
from h2olab.core.errors import ConnectionFailed
from h2olab.core.results import PARAMETER_STATES, build_payload, describe_limit, get_unit

from .. import dates, theme, widgets
from ..charts import Gauge
from ..summary import IrcaSummary
from .base import View

PREVIEW_DELAY_MS = 600
# Por debajo de este ancho el IRCA pasa a una barra fija al pie
SIDE_SUMMARY_WIDTH = 940
ASIDE_WIDTH = 300
_HEADERS = (("Parámetro", 170), ("Valor medido", 96), ("Aceptable", 100), ("Escala", 120), ("Estado", 110))
_EMPTY_MESSAGE = "Escriba los valores medidos para ver el IRCA."


class ResultFormView(View):
    section = "results"

    def start(self):
        self.result_id = self.params.get("result_id")
        self.sample_id = self.params["sample_id"]
        self.title = "Editar resultado" if self.result_id else "Registrar resultado"
        self._pending_preview = None
        self._sequence = 0
        self.gauges = {}
        self.marks = {}
        self._extras = {}
        self._layout = None
        self.build_page(f"{self.title}, muestra #{self.sample_id}", back=self._leave)
        self.load(self._fetch, self._show)

    def _leave(self):
        if self.result_id:
            self.window.navigate("result", result_id=self.result_id)
        else:
            self.window.navigate("samples", filter="pendientes")

    def _fetch(self):
        api = self.ctx.api
        sample = api.get_sample(self.sample_id)
        result = api.get_result(self.result_id) if self.result_id else {}
        name = sample.get("NombreCompleto") or api.find_client_name(sample.get("documento"))
        return sample, name, result, api.list_result_parameters()

    # Construcción

    def _show(self, data):
        sample, name, result, self.parameters = data
        described = ", ".join(part for part in (name, sample.get("punto_muestreo")) if part)
        self.add(widgets.Text(self.page, f"{described}. Deje vacío lo que no analizó.", 14, "muted"))
        self.aside = self._build_aside()
        panel = self.add(widgets.Panel(self.page))
        self.fields["fecha_resultado"] = widgets.Field(
            panel, "Fecha del resultado (DD/MM/AAAA)", dates.show_date(result.get("fecha_resultado") or date.today()),
            on_change=lambda _text: self._touch("fecha_resultado"), width=220)
        self.fields["fecha_resultado"].pack(anchor="w", padx=16, pady=(12, 8))
        self._build_grid(panel, result)
        self.reflow_now()
        self.dirty = False
        self._preview()
        first = self.parameters[0]["nom_bd"] if self.parameters else "fecha_resultado"
        self.after_idle(self.fields[first].focus)

    def _build_aside(self):
        holder = ctk.CTkFrame(self, fg_color="transparent", width=ASIDE_WIDTH)
        self.summary = IrcaSummary(holder)
        self.save_button = widgets.Button(holder, "Guardar resultado", self.save, "primary", "check", height=40)
        return holder

    def _build_grid(self, panel, result):
        self.grid_box = ctk.CTkFrame(panel, fg_color="transparent")
        self.grid_box.pack(fill="x", padx=10, pady=(0, 12))
        self._titles = [widgets.Text(self.grid_box, title, 13, "muted", "medium", wrap=False)
                        for title, _width in _HEADERS]
        for row, parameter in enumerate(self.parameters, start=1):
            self._add_measure(row, parameter, result.get(parameter["nom_bd"]))

    def _add_measure(self, row, parameter, value):
        key = parameter["nom_bd"]
        unit = get_unit(parameter)
        grid = self.grid_box
        name = ctk.CTkFrame(grid, fg_color="transparent")
        name.grid(row=row, column=0, sticky="ew", padx=6, pady=4)
        widgets.Text(name, f"{parameter['Nom_parametro']}{f' ({unit})' if unit else ''}", 14).pack(fill="x")
        below = widgets.Text(name, f"Aceptable: {describe_limit(parameter)}", 12, "muted")
        field = _ValueField(grid, parameter["Nom_parametro"], "" if value is None else value,
                            lambda _text: self._change(key))
        field.grid(row=row, column=1, sticky="w", padx=6)
        field.entry.bind("<Return>", lambda _e: self.save(), add="+")
        self.fields[key] = field
        limit = widgets.Text(grid, describe_limit(parameter), 13, "muted")
        self.gauges[key] = Gauge(grid, parameter, field.get())
        self.marks[key] = widgets.Text(grid, "", 13, "muted")
        self._extras[key] = (row, below, limit, self.gauges[key])

    # Disposición

    def reflow(self, width):
        """Con poco ancho el IRCA pasa al pie; con menos, la escala y la columna aceptable se quitan."""
        side = width >= SIDE_SUMMARY_WIDTH
        room = sum(size for _title, size in _HEADERS) + 40
        layout = side, not side or width - ASIDE_WIDTH >= room
        if layout == self._layout:
            return
        self._layout = layout
        self._arrange_aside(side)
        self._arrange_grid(layout[1])

    def _arrange_aside(self, side):
        for widget in (self.aside, self.summary, self.save_button):
            widget.pack_forget()
        where = {"side": "right", "fill": "y", "padx": (0, 16)} if side else {"side": "bottom", "fill": "x",
                                                                             "padx": 20}
        self.aside.pack(pady=(0, 8), before=self.page._parent_frame, **where)
        self.summary.set_compact(not side)
        self.save_button.configure(width=ASIDE_WIDTH if side else 200)
        if side:
            self.summary.pack(fill="x")
            self.save_button.pack(fill="x", pady=10)
        else:
            self.save_button.pack(side="right", padx=(10, 0))
            self.summary.pack(side="left", fill="x", expand=True)

    def _arrange_grid(self, show_extras):
        """Sin la columna aceptable, el límite pasa bajo el nombre."""
        columns = (0, 1, 2, 3, 4) if show_extras else (0, 1, 4)
        for column in range(len(_HEADERS)):
            self.grid_box.columnconfigure(column, weight=0, minsize=0)
            self._titles[column].grid_remove()
        for position, index in enumerate(columns):
            minimum = round(_HEADERS[index][1] * theme.get_scale(self))
            self.grid_box.columnconfigure(position, weight={0: 3, 1: 0}.get(position, 1), minsize=minimum)
            self._titles[index].grid(row=0, column=position, sticky="w", padx=6)
        for key, (row, below, limit, gauge) in self._extras.items():
            if show_extras:
                below.pack_forget()
                limit.grid(row=row, column=2, sticky="ew", padx=6)
                gauge.grid(row=row, column=3, sticky="ew", padx=6)
            else:
                below.pack(fill="x")
                limit.grid_remove()
                gauge.grid_remove()
            self.marks[key].grid(row=row, column=len(columns) - 1, sticky="ew", padx=6)

    # Vista previa

    def _touch(self, name):
        self.dirty = True
        self.fields[name].set_error("")

    def _change(self, key):
        self._touch(key)
        self.gauges[key].set_value(self.fields[key].get())
        self._cancel_preview()
        # Las respuestas de lo escrito antes ya no corresponden
        self._sequence += 1
        self._pending_preview = self.after(PREVIEW_DELAY_MS, self._preview)

    def _cancel_preview(self):
        if self._pending_preview:
            self.after_cancel(self._pending_preview)
            self._pending_preview = None

    def destroy(self):
        if getattr(self, "_pending_preview", None):
            self._cancel_preview()
        super().destroy()

    def _read_values(self):
        return {p["nom_bd"]: self.fields[p["nom_bd"]].get().strip() for p in self.parameters}

    def _preview(self):
        self._pending_preview = None
        self._sequence += 1
        sequence = self._sequence
        written = {key: value for key, value in self._read_values().items() if value}
        if not written:
            self._show_states({})
            self.summary.show(None, _EMPTY_MESSAGE)
            return

        def show(preview):
            if sequence != self._sequence or not self.alive:
                return
            if preview is None:
                self.summary.show(None, "El IRCA se calcula al guardar.")
                return
            states = preview.get("parametros", {})
            invalid = any(state.get("estado") == "invalido" for state in states.values())
            self._show_states(states)
            self.summary.show(preview, "Corrija los valores señalados para ver el IRCA." if invalid else "")

        def fail(error):
            if sequence != self._sequence:
                return
            if isinstance(error, ConnectionFailed):
                self.window.set_online(False)
            if error.status == 401:
                self.ctx.report_error(error)
            else:
                self.summary.show(None, notices.describe_error(error).message)

        self.request(lambda: self.ctx.api.preview_irca(written), show, on_error=fail)

    def _show_states(self, states):
        for parameter in self.parameters:
            key = parameter["nom_bd"]
            state = states.get(key) or {}
            status = state.get("estado")
            label, tone = "", "muted"
            if status in PARAMETER_STATES:
                label, _icon, tone = PARAMETER_STATES[status]
            self.marks[key].configure(text=state.get("mensaje") or label, text_color=theme.color(tone))
            self.gauges[key].set_value(self.fields[key].get(), status)

    # Guardar

    def save(self):
        if not self.loaded or self.locked:
            return
        day = dates.parse_date(self.fields["fecha_resultado"].get())
        if day is None:
            self.mark_fields({"fecha_resultado": dates.DATE_ERROR})
            self.window.notify(notices.Notice(notices.VALIDATION, notices.CHECK_FIELDS))
            return
        payload = build_payload(self._read_values(), day, None if self.result_id else self.sample_id)
        self.request(lambda: self.ctx.api.save_result(payload, self.result_id), self._finish,
                     key=f"save-result:{self.result_id or self.sample_id}", button=self.save_button,
                     on_error=self.reject_fields)

    def _finish(self, saved):
        self.window.succeed(notices.SAVED)
        if self.alive:
            self.dirty = False
            self.window.navigate("result", result_id=saved["id_resultado"])


class _ValueField(widgets.Field):
    """Campo de una medición: sin etiqueta visible, porque el nombre está en la primera columna."""

    def __init__(self, parent, label, value, on_change):
        super().__init__(parent, label, value, on_change, justify="right", width=90)
        self.title_label.grid_remove()
