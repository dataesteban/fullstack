"""Registro y edición de un resultado, con el IRCA que calcula el servidor mientras se escribe."""

from datetime import date

from kivy.clock import Clock
from kivy.metrics import dp

from ...core import notices
from ...core.errors import ConnectionFailed
from ...core.formats import format_date
from ...core.results import (PARAMETER_STATES, build_payload, describe_level, describe_limit,
                             describe_verdict, get_unit)
from .. import widgets
from ..dialogs import DateDialog
from ..gauges import Gauge
from .base import Screen
from .results import build_reading

PREVIEW_DELAY = 0.6


class ResultFormScreen(Screen):
    has_back = True
    locks_fields = True

    def __init__(self, ctx, params):
        super().__init__(ctx, params)
        self.result_id = params.get("result_id")
        self.title = "Editar resultado" if self.result_id else "Registrar resultado"
        self.fields = {}
        self.gauges = {}
        self.marks = {}
        self.values = {}
        self.date = date.today().isoformat()
        self._dirty = False
        self._ready = False
        self._sequence = 0
        self._pending_preview = None
        self.footer = widgets.Stack(gap=8, pad=12)
        widgets.paint(self.footer, "surface", "border", 0)
        self.summary = widgets.Stack(gap=4)
        self.save_button = widgets.ThemedButton("Guardar resultado", self.save, "check", "primary", "save-result")

    def build_footer(self):
        return self.footer

    def on_enter(self):
        self._sending = self.follow(self._build_save_key(), self._leave_saved, self._reject, self.save_button)
        self.load(self._fetch, self._show)

    def _build_save_key(self):
        return f"save-result-{self.result_id or 'new-' + str(self.params['sample_id'])}"

    def handle_back(self):
        if not self._dirty:
            return False
        self.confirm("¿Salir sin guardar?", "Se perderá lo que escribió.", "Salir", self._leave)
        return True

    def _leave(self):
        self._dirty = False
        self.ctx.nav.back()

    def dispose(self):
        super().dispose()
        self._cancel_preview()

    def _fetch(self):
        api = self.ctx.api
        sample = api.get_sample(self.params["sample_id"])
        result = api.get_result(self.result_id) if self.result_id else {}
        return sample, result, api.list_result_parameters()

    def _show(self, data):
        sample, result, parameters = data
        self.parameters = parameters
        name = sample.get("NombreCompleto") or f"Documento {sample.get('documento')}"
        self.page.add(widgets.Text(
            f"Muestra #{sample['id_muestra']}, {name}. Deje vacío lo que no analizó.", 14, "muted"))
        if self._sending:
            # Se muestra lo que se envió, no lo que el servidor tenía antes
            self.date, values = self._sending.snapshot
            result = {**result, **values}
        else:
            self.date = result.get("fecha_resultado") or self.date
        self.date_field = widgets.PickerField(
            "Fecha del resultado", format_date(self.date), "calendar",
            lambda: DateDialog(self.date, self._set_date).open(), test_id="fecha_resultado")
        self.fields["fecha_resultado"] = self.date_field
        self.page.add(self.date_field)
        for parameter in parameters:
            self._add_measure(parameter, result.get(parameter["nom_bd"]))
        self.footer.add_widget(self.summary)
        self.footer.add_widget(self.save_button)
        self._ready = True
        if self._sending:
            # Los campos recién creados también quedan bloqueados
            self.follow(self._build_save_key(), self._leave_saved, self._reject, self.save_button)
        self._preview()

    def _add_measure(self, parameter, value):
        key = parameter["nom_bd"]
        self.values[key] = str(value or "")
        unit = f" ({get_unit(parameter)})" if get_unit(parameter) else ""
        field = widgets.TextField(f"{parameter['Nom_parametro']}{unit}", self.values[key], keyboard="tel",
                                  max_length=14, align="right", test_id=key,
                                  on_change=lambda text: self._change(key, text))
        field.input.bind(focus=lambda _w, focused: focused and self.page.scroll_to(field, padding=dp(12)))
        gauge = Gauge(parameter, self.values[key])
        mark = widgets.Text(f"Aceptable: {describe_limit(parameter)}", 12, "muted")
        self.fields[key], self.gauges[key], self.marks[key] = field, gauge, mark
        self.page.add(widgets.Panel(field, mark, gauge, gap=6, pad=12))

    def _set_date(self, value):
        self.date = value
        self._dirty = True
        self.date_field.show(format_date(value))

    def _change(self, key, text):
        self.values[key] = text
        self._dirty = True
        self.fields[key].set_error("")
        self.gauges[key].update(text, None)
        self._cancel_preview()
        # Las respuestas de lo escrito antes ya no corresponden
        self._sequence += 1
        self._pending_preview = Clock.schedule_once(lambda _dt: self._preview(), PREVIEW_DELAY)

    def _cancel_preview(self):
        if self._pending_preview:
            self._pending_preview.cancel()
            self._pending_preview = None

    def _preview(self):
        self._pending_preview = None
        self._sequence += 1
        sequence = self._sequence
        written = {key: value.strip() for key, value in self.values.items() if value.strip()}
        if not written:
            self._show_summary(None, "Escriba los valores medidos para ver el IRCA.")
            return

        def show(preview):
            if sequence != self._sequence:
                return
            if preview is None:
                self._show_summary(None, "El IRCA se calcula al guardar.")
            else:
                states = preview.get("parametros", {})
                invalid = any(state.get("estado") == "invalido" for state in states.values())
                self._show_states(states)
                self._show_summary(preview, "Corrija los valores señalados para ver el IRCA." if invalid else "")

        def fail(error):
            if sequence != self._sequence:
                return
            if isinstance(error, ConnectionFailed):
                self.ctx.shell.set_online(False)
            if error.status == 401:
                self.ctx.report_error(error)
            else:
                self._show_summary(None, error.message)

        self.request(lambda: self.ctx.api.preview_irca(written), show, on_error=fail)

    def _show_states(self, states):
        for parameter in self.parameters:
            key = parameter["nom_bd"]
            state = states.get(key) or {}
            status = state.get("estado")
            limit = f"Aceptable: {describe_limit(parameter)}"
            mark = self.marks[key]
            if status in PARAMETER_STATES:
                label, _icon, tone = PARAMETER_STATES[status]
                mark.text = f"{state.get('mensaje') or label}. {limit}"
                mark.color = widgets.theme.color(tone)
            else:
                mark.text, mark.color = limit, widgets.theme.color("muted")
            self.gauges[key].update(self.values[key], status)

    def _show_summary(self, preview, message):
        self.summary.clear_widgets()
        if preview and preview.get("irca") is not None:
            level = describe_level(preview)
            details = widgets.Stack(
                widgets.Chip(level.label, level.icon, level.key),
                widgets.Text(describe_verdict(preview), 15, weight="RobotoMedium"),
                gap=4, pos_hint={"center_y": 0.5})
            row = widgets.BoxLayout(size_hint_y=None, height=dp(52), spacing=dp(14))
            reading = build_reading(preview["irca"], 36)
            reading.pos_hint = {"center_y": 0.5}
            row.add_widget(reading)
            row.add_widget(details)
            self.summary.add_widget(row)
        else:
            self.summary.add_widget(widgets.Text(message or "Aún no hay IRCA para estos valores.", 13, "muted"))
        for alert in (preview or {}).get("alertas", []):
            self.summary.add_widget(widgets.Text(alert, 12, "medium"))

    def save(self):
        if not self._ready:
            return
        payload = build_payload(self.values, self.date,
                                None if self.result_id else self.params["sample_id"])
        # Ya enviado: salir no pierde nada
        self._dirty = False
        self.submit(self._build_save_key(), lambda: self.ctx.api.save_result(payload, self.result_id),
                    self._leave_saved, self._reject,
                    committed=lambda _saved: self.ctx.notifier.succeed(notices.SAVED),
                    snapshot=(self.date, dict(self.values)), button=self.save_button)

    def _leave_saved(self, saved):
        self._dirty = False
        if self.result_id:
            self.ctx.nav.back()
        else:
            self.ctx.nav.replace("result", result_id=saved["id_resultado"])

    def _reject(self, error):
        self._dirty = True
        if error.fields:
            self.show_field_errors(self.fields, error)
        else:
            self.ctx.report_error(error)
