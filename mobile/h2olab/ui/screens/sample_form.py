"""Formulario de muestra en tres pasos: Cliente, Lugar y Confirmar."""

import logging

from kivy.metrics import dp

from ...core import notices, samples
from ...core.errors import ConnectionFailed, ResponseTimeout
from ...core.formats import format_date
from ...offline import items, policy
from .. import widgets
from ..dialogs import DateDialog, OptionDialog, TimeDialog
from .base import Screen

logger = logging.getLogger("h2olab")

CONFLICT = 409
SENT_WITH_OTHER_DATA = "Esta muestra ya se había enviado con otros datos."
SAVE_AS_NEW = "Guardar como muestra nueva"
DISCARD = "Descartar lo escrito"
COORDINATE_LABELS = {"latitud": "Latitud", "longitud": "Longitud", "altitud": "Altitud (m)"}


class SampleFormScreen(Screen):
    has_back = True
    locks_fields = True

    def __init__(self, ctx, params):
        super().__init__(ctx, params)
        self.draft = self._resolve_draft()
        editing = self.draft.sample_id is not None
        new_title = "Corregir muestra" if "queued" in params else "Nueva muestra"
        self.title = f"Editar muestra #{self.draft.sample_id}" if editing else new_title
        self.fields = {}
        self.errors = params.pop("errors", {})
        self._wants_next = False
        self._looking_up = set()

    def _resolve_draft(self):
        """La muestra nueva se conserva al salir; la edición parte de lo guardado."""
        if "sample" in self.params:
            if "draft" not in self.params:
                sample = self.params["sample"]
                sending = self.ctx.outbox.find(_build_save_key(sample["id_muestra"]))
                self.params["draft"] = (sending.snapshot if sending
                                        else samples.SampleDraft.create_from_sample(sample))
            return self.params["draft"]
        sending = self.ctx.outbox.find(_build_save_key(None))
        if sending:
            return sending.snapshot
        if "queued" in self.params and self._restore_queued():
            return self.params["draft"]
        if self.ctx.sample_draft is None:
            self.ctx.sample_draft = samples.SampleDraft.create_new(self.ctx.settings.last_place)
        self.ctx.sample_draft.refresh_moment()
        return self.ctx.sample_draft

    def _restore_queued(self):
        """Lo guardado que se va a corregir; False si ya no está."""
        if "draft" not in self.params:
            item = self.ctx.queue.find(self.params["queued"])
            if item is None:
                del self.params["queued"]
                return False
            self.params["draft"] = items.restore_draft(item)
            self.params["errors"] = dict(item["fields"])
        return True

    def on_enter(self):
        # Si se está guardando, se reabre donde está el botón con su estado
        if self.ctx.outbox.find(_build_save_key(self.draft.sample_id)):
            self.draft.step = samples.STEP_CONFIRM
        self._render()

    def on_resume(self):
        self.draft.refresh_moment()
        if self.draft.step == samples.STEP_CONFIRM:
            self._render()

    def handle_back(self):
        if self.draft.step == samples.STEP_CLIENT:
            return False
        self._go_to_step(self.draft.step - 1)
        return True

    def dispose(self):
        super().dispose()
        self.ctx.locator.cancel()

    # Dibujo

    def _render(self):
        self.page.body.clear_widgets()
        self.fields = {}
        self.page.add(_build_steps(self.draft.step))
        builders = (self._build_client_step, self._build_place_step, self._build_confirm_step)
        builders[self.draft.step]()
        self._add_next_button()
        last = self.draft.step == samples.STEP_CONFIRM
        self.follow(_build_save_key(self.draft.sample_id), self._leave_saved, self._reject,
                    self.next_button if last else None)
        for name, message in self.errors.items():
            if name in self.fields:
                self.fields[name].set_error(message)
        self.page.scroll_y = 1

    def _add_next_button(self):
        last = self.draft.step == samples.STEP_CONFIRM
        text, icon = ("Guardar muestra", "check") if last else ("Siguiente", None)
        self.next_button = widgets.ThemedButton(text, self.save if last else self.go_next, icon, "primary",
                                          "save-sample" if last else "next")
        # Avanzar entre pasos sigue permitido mientras se guarda
        self.next_button.keeps_working = True
        self.page.add(self.next_button)

    def _add_field(self, name, label, **options):
        field = widgets.TextField(label, self.draft.data[name],
                                  on_change=lambda text: self._write(name, text),
                                  test_id=name, **options)
        self.fields[name] = field
        return field

    def _write(self, name, text):
        """Guarda lo escrito y quita el error del campo."""
        self.draft.set_value(name, text)
        self.errors.pop(name, None)
        if name in self.fields:
            self.fields[name].set_error("")

    def _go_to_step(self, step, errors=None):
        self.draft.step = step
        self.errors = errors or {}
        self._wants_next = False
        self._render()

    # Paso 1: cliente

    def _build_client_step(self):
        self.client_area = widgets.Stack(gap=8)
        document = widgets.TextField("Documento del cliente", self.draft.data["documento"],
                                     on_change=self._change_document, keyboard="number", max_length=10,
                                     on_leave=self._look_up_client, test_id="documento")
        self.fields["documento"] = document
        self.page.add(document)
        self.page.add(self.client_area)
        self.page.add(self._add_field("punto_muestreo", "Punto de muestreo", max_length=100))
        self._draw_client()
        self._look_up_client()

    def _change_document(self, text):
        self._stop_waiting()
        self._write("documento", text)
        self._draw_client()

    def _draw_client(self):
        self.client_area.clear_widgets()
        self.fields.pop("NombreCompleto", None)
        if self.draft.client_name:
            self.client_area.add_widget(
                widgets.Chip(self.draft.client_name, "account-circle-outline", "pending"))
        elif self.draft.is_new_client:
            label = ("Sin conexión: escriba el nombre del cliente" if self._is_unverified()
                     else "Cliente nuevo: escriba el nombre")
            self.client_area.add_widget(self._add_field("NombreCompleto", label, max_length=70))

    def _is_unverified(self):
        """El documento no se pudo consultar: el servidor decidirá si el cliente ya existe."""
        return getattr(self.draft, "unverified_document", None) == str(self.draft.data["documento"])

    def _look_up_client(self):
        document = str(self.draft.data["documento"]).strip()
        checked = self.draft.checked_document == document or document in self._looking_up
        if checked or not (document.isascii() and document.isdigit()):
            return
        self._looking_up.add(document)

        def show(name):
            self._looking_up.discard(document)
            self.draft.set_client(document, name)
            if self.draft.step == samples.STEP_CLIENT:
                self._draw_client()
                self._resume_next()

        def fail(error):
            self._looking_up.discard(document)
            self.ctx.report_error(error)
            if policy.classify(error) == policy.WAIT:
                self._continue_unverified(document)
            else:
                self._stop_waiting()

        self.request(lambda: self.ctx.api.find_client_name(document), show, on_error=fail)

    def _continue_unverified(self, document):
        """Sin poder consultar, se pide el nombre y se sigue."""
        self.draft.set_client(document, None)
        self.draft.unverified_document = document
        if self.draft.step != samples.STEP_CLIENT:
            return
        self._draw_client()
        if str(self.draft.data["NombreCompleto"]).strip():
            self._resume_next()
        else:
            self._stop_waiting()

    def _resume_next(self):
        if self._wants_next:
            self._stop_waiting()
            self.go_next()

    def _stop_waiting(self):
        if self._wants_next:
            self._wants_next = False
            self.next_button.set_busy(False)

    def go_next(self):
        document = str(self.draft.data["documento"]).strip()
        waiting = (self.draft.step == samples.STEP_CLIENT and document.isascii() and document.isdigit()
                   and self.draft.checked_document != document)
        if waiting:
            self._wants_next = True
            self.next_button.set_busy(True, "Consultando documento...")
            self._look_up_client()
            return
        errors = self.draft.validate_step(self.draft.step)
        if errors:
            if "NombreCompleto" in errors and self._is_unverified():
                errors["NombreCompleto"] = "Sin conexión: escriba el nombre del cliente."
            self.errors = errors
            self._render()
            self.ctx.notifier.show(notices.Notice(notices.VALIDATION, notices.CHECK_FIELDS))
            return
        self.ctx.notifier.clear()
        self._go_to_step(self.draft.step + 1)

    # Paso 2: lugar

    def _build_place_step(self):
        self.department = self._build_place_picker("id_departamento", "Departamento")
        self.municipality = self._build_place_picker("id_municipio", "Municipio")
        self.page.add(self._add_field("direccion", "Dirección", max_length=100))
        self.gps_area = widgets.Stack(gap=10)
        self.page.add(self.gps_area)
        self._load_places()
        if not self.draft.data["latitud"] and not self.draft.gps_message:
            self.locate()
        else:
            self._draw_gps()

    def _build_place_picker(self, name, label):
        picker = widgets.PickerField(label, "", "menu-down", lambda: self._choose_place(name, label),
                                     "Cargando..." if self.draft.data[name] else "Elegir", name)
        self.fields[name] = picker
        self.page.add(picker)
        return picker

    def _load_places(self):
        """Primero lo guardado en el teléfono; la respuesta del servidor lo renueva."""
        self._places = {"id_departamento": [], "id_municipio": []}
        self._fetch_places(self.ctx.api.list_departments, self.ctx.places.list_departments(),
                           self.ctx.places.save_departments, self._show_departments)
        self._load_municipalities()

    def _show_departments(self, rows):
        self._places["id_departamento"] = [(row["id_departamento"], row["DepNombre"]) for row in rows]
        self._show_place("id_departamento", self.department)

    def _load_municipalities(self):
        department = self.draft.data["id_departamento"]
        self._places["id_municipio"] = []
        if not department:
            self.municipality.show("")
            return

        def show(rows):
            if self.draft.data["id_departamento"] != department:
                return
            self._places["id_municipio"] = [(row["id_municipio"], row["CiuNombre"]) for row in rows]
            self._show_place("id_municipio", self.municipality)

        self._fetch_places(lambda: self.ctx.api.list_municipalities(department),
                           self.ctx.places.list_municipalities(department),
                           lambda rows: self.ctx.places.save_municipalities(department, rows), show)

    def _fetch_places(self, work, saved, keep, show):
        if saved:
            show(saved)

        def refresh(rows):
            keep(rows)
            show(rows)

        def fail(error):
            if saved and isinstance(error, ConnectionFailed):
                self.ctx.shell.set_online(False)
            else:
                self.ctx.report_error(error)

        self.request(work, refresh, on_error=fail)

    def _show_place(self, name, picker):
        picker.show(dict(self._places[name]).get(self.draft.data[name], ""))

    def _choose_place(self, name, label):
        options = self._places[name]
        if not options:
            missing_department = name == "id_municipio" and not self.draft.data["id_departamento"]
            if missing_department:
                self.municipality.set_error("Elija primero el departamento.")
            else:
                self._load_places()
            return
        OptionDialog(label, options, self.draft.data[name], lambda value: self._set_place(name, value)).open()

    def _set_place(self, name, value):
        if self.draft.data[name] == value:
            return
        self.draft.set_value(name, value)
        self.fields[name].set_error("")
        if name == "id_departamento":
            self._show_place(name, self.department)
            self.municipality.show("")
            self._load_municipalities()
        else:
            self._show_place(name, self.municipality)

    # GPS

    def locate(self):
        self.draft.gps_message = "Buscando señal de GPS..."
        self.draft.gps_manual = False
        self._draw_gps()
        self.ctx.locator.locate(self._use_location, self._write_location)

    def _use_location(self, latitude, longitude, altitude):
        self.draft.set_value("latitud", f"{latitude:.6f}")
        self.draft.set_value("longitud", f"{longitude:.6f}")
        self.draft.set_value("altitud", "" if altitude is None else f"{altitude:.1f}")
        self.draft.gps_message = None
        if altitude is None:
            self._write_location("El GPS no entregó la altitud: escríbala a mano.")
        else:
            self._draw_gps()

    def _write_location(self, reason):
        self.draft.gps_message = reason
        self.draft.gps_manual = True
        self._draw_gps()

    def _draw_gps(self):
        if self.draft.step != samples.STEP_PLACE:
            return
        self.gps_area.clear_widgets()
        for name in samples.COORDINATE_FIELDS:
            self.fields.pop(name, None)
        message = self.draft.gps_message
        if self.draft.gps_manual:
            self._build_manual_location(message)
        elif message:
            self.gps_area.add_widget(widgets.Panel(widgets.Text(message, 14, "muted")))
            self.gps_area.add_widget(widgets.ThemedButton(
                "Escribir a mano", lambda: self._stop_and_write(""), "pencil-outline", test_id="manual-gps"))
        else:
            self._build_fixed_location()
        for name in samples.COORDINATE_FIELDS:
            if name in self.errors and name in self.fields:
                self.fields[name].set_error(self.errors[name])

    def _build_manual_location(self, reason):
        if reason:
            self.gps_area.add_widget(widgets.Text(reason, 13, "muted"))
        for name, label in COORDINATE_LABELS.items():
            self.gps_area.add_widget(self._add_field(name, label, keyboard="tel", max_length=20))
        self.gps_area.add_widget(widgets.ThemedButton("Intentar con GPS", self.locate, "crosshairs-gps",
                                                test_id="retry-gps"))

    def _build_fixed_location(self):
        data = self.draft.data
        summary = widgets.Stack(
            widgets.Text("Ubicación tomada", 14, weight="RobotoMedium"),
            widgets.Text(f"{data['latitud']}, {data['longitud']}, {data['altitud']} m", 13, "muted"),
            gap=2, pos_hint={"center_y": 0.5})
        row = widgets.BoxLayout(size_hint_y=None, height=dp(64), spacing=dp(12), padding=[dp(14), dp(8)])
        widgets.paint(row, "surface", "border", 8)
        icon = widgets.Icon("crosshairs-gps", 26, "none")
        icon.pos_hint = {"center_y": 0.5}
        edit = widgets.IconButton("pencil-outline", lambda: self._stop_and_write(""), test_id="manual-gps")
        edit.pos_hint = {"center_y": 0.5}
        for widget in (icon, summary, edit):
            row.add_widget(widget)
        self.gps_area.add_widget(row)

    def _stop_and_write(self, reason):
        self.ctx.locator.cancel()
        self._write_location(reason)

    # Paso 3: confirmar

    def _build_confirm_step(self):
        data = self.draft.data
        name = self.draft.client_name or data["NombreCompleto"] or f"Documento {data['documento']}"
        self.page.add(widgets.Details([("Cliente", name), ("Punto", data["punto_muestreo"]),
                                       ("Dirección", data["direccion"])]))
        self.page.add(self._build_type_picker())
        for date_name, time_name, label in (("fecha_muestreo", "hora_muestreo", "muestreo"),
                                            ("fecha_rrecepcion", "hora_rrecepcion", "recepción")):
            self.page.add(widgets.Row(self._build_date_picker(date_name, f"Fecha de {label}"),
                                      self._build_time_picker(time_name, "Hora")))
        self._build_optional_fields()

    def _build_type_picker(self):
        options = [(value, value) for value in samples.SAMPLE_TYPES]

        def choose(value):
            self.draft.set_value("tipo_muestra", value)
            picker.show(value)

        picker = widgets.PickerField(
            "Tipo de muestra", self.draft.data["tipo_muestra"], "menu-down",
            lambda: OptionDialog("Tipo de muestra", options, self.draft.data["tipo_muestra"], choose).open(),
            test_id="tipo_muestra")
        self.fields["tipo_muestra"] = picker
        return picker

    def _build_date_picker(self, name, label):
        def choose(value):
            self.draft.set_value(name, value)
            picker.show(format_date(value))

        picker = widgets.PickerField(label, format_date(self.draft.data[name]), "calendar",
                                     lambda: DateDialog(self.draft.data[name], choose).open(), test_id=name)
        self.fields[name] = picker
        return picker

    def _build_time_picker(self, name, label):
        def choose(value):
            self.draft.set_value(name, value)
            picker.show(value)

        picker = widgets.PickerField(label, self.draft.data[name], "clock-outline",
                                     lambda: TimeDialog(self.draft.data[name], choose).open(), test_id=name)
        picker.size_hint_x = 0.7
        self.fields[name] = picker
        return picker

    def _build_optional_fields(self):
        filled = any(self.draft.data[name] or name in self.errors for name, _ in samples.OPTIONAL_FIELDS)
        if not (filled or self.params.get("show_optional")):
            self.page.add(widgets.ThemedButton("Datos de campo y observaciones", self._show_optional, "plus",
                                         test_id="optional"))
            return
        for name, label in samples.OPTIONAL_FIELDS:
            notes = name == "Observaciones"
            self.page.add(self._add_field(name, label, max_length=300 if notes else 100, multiline=notes))

    def _show_optional(self):
        self.params["show_optional"] = True
        self._render()

    # Guardado

    def save(self):
        for step in (samples.STEP_CLIENT, samples.STEP_PLACE, samples.STEP_CONFIRM):
            errors = self.draft.validate_step(step)
            if errors:
                self._go_to_step(step, errors)
                self.ctx.notifier.show(notices.Notice(notices.VALIDATION, notices.CHECK_FIELDS))
                return
        draft = self.draft
        draft.freeze_moment()
        payload = draft.build_payload()
        if draft.sample_id is None:
            self._queue_new(draft, payload)
            return
        self.submit(_build_save_key(draft.sample_id),
                    lambda: self.ctx.api.save_sample(payload, draft.sample_id), self._leave_saved, self._reject,
                    committed=lambda _saved: self.ctx.notifier.succeed(notices.SAVED), snapshot=draft,
                    button=self.next_button)

    def _queue_new(self, draft, payload):
        """Una muestra nueva se guarda en el teléfono antes de enviarla: nada la pierde."""
        queue, key = self.ctx.queue, _build_save_key(None)
        if self.ctx.outbox.find(key):
            return
        replaces = self.params.get("replaces")
        item = items.build_item(draft, payload, *queue.get_owner(),
                                previous=queue.find(replaces or draft.send_key))
        must_wait = queue.has_others_waiting(draft.send_key)
        try:
            queue.add(item)
        except OSError:
            logger.exception("No se pudo guardar la muestra en el teléfono")
            self.ctx.notifier.show(notices.Notice(notices.RULE, "No fue posible guardar en el teléfono."))
            return
        self.params.pop("replaces", None)
        if self.ctx.sample_draft is draft:
            self.ctx.sample_draft = None
        self.ctx.settings.save_last_place(draft.data["id_departamento"], draft.data["id_municipio"])
        if must_wait:
            # Se envían en orden: esta sale después de las anteriores
            self._show_queue(None)
            queue.flush()
            return
        self.ctx.outbox.reserve(key, draft)
        self.follow(key, self._leave_saved, self._reject_new, self.next_button)
        self.ctx.outbox.launch(key, lambda done: queue.deliver(draft.send_key, done),
                               committed=lambda _saved: self.ctx.notifier.succeed(notices.SAVED),
                               report=self._report_kept)

    def _show_queue(self, error):
        self.ctx.nav.reset("queue")
        self.ctx.notifier.succeed(_describe_kept(error))

    def _report_kept(self, error):
        """Falló y ya no se está en el formulario."""
        if policy.classify(error) == policy.WAIT:
            self.ctx.notifier.succeed(_describe_kept(error))
        else:
            self.ctx.report_error(error)

    def _reject_new(self, error):
        """La muestra sigue guardada en el teléfono sea cual sea la respuesta."""
        outcome = policy.classify(error)
        if outcome == policy.WAIT:
            self._show_queue(error)
        elif outcome == policy.SESSION:
            self.ctx.report_error(error)
        elif error.status == CONFLICT or (error.status == 422 and error.fields):
            # Se corrige aquí mismo; si se sale, queda en Por enviar como rechazada
            self.params["queued"] = self.draft.send_key
            self.params["draft"] = self.draft
            self._reject(error)
        else:
            self.ctx.nav.reset("queue")
            self.ctx.report_error(error)

    def _leave_saved(self, saved):
        if self.draft.sample_id is None:
            self.ctx.nav.replace("sample", sample_id=saved["id_muestra"])
        else:
            self.ctx.nav.back()

    def _reject(self, error):
        if error.status == CONFLICT and self.draft.send_key:
            self._report_conflict(error)
            self._resolve_conflict()
        elif error.status == 422 and error.fields:
            step = min(samples.find_step(name) for name in error.fields)
            if "NombreCompleto" in error.fields:
                self.draft.set_client(self.draft.data["documento"], None)
            items.open_rejected_location(self.draft, error.fields)
            self._go_to_step(step, dict(error.fields))
            self.ctx.report_error(error, shown_fields=tuple(self.fields))
        else:
            self.ctx.report_error(error)

    def _report_conflict(self, error):
        # El texto del servidor habla de la clave de envío, que la persona no conoce
        if "otros datos" in error.message:
            self.ctx.notifier.show(notices.Notice(notices.RULE, SENT_WITH_OTHER_DATA))
        else:
            self.ctx.report_error(error)

    def _resolve_conflict(self):
        """La clave ya se usó: ese envío llegó antes. La persona decide qué hacer con lo escrito."""
        actions = {SAVE_AS_NEW: self._save_as_new, DISCARD: self._discard_draft}
        OptionDialog("Este formulario ya se había enviado", [(name, name) for name in actions], None,
                     lambda name: actions[name]()).open()

    def _save_as_new(self):
        self.params["replaces"] = self.draft.send_key
        self.draft.renew_key()
        self.save()

    def _discard_draft(self):
        self.ctx.queue.discard(self.draft.send_key)
        self.ctx.sample_draft = None
        self.ctx.nav.reset("samples")


def _describe_kept(error):
    if isinstance(error, ResponseTimeout):
        return "El servidor tardó en responder. La muestra quedó en Por enviar y no se duplicará."
    if error is None or isinstance(error, ConnectionFailed):
        return "Guardada en el teléfono. Se enviará al volver la conexión."
    return "Guardada en el teléfono. El servidor no pudo recibirla; se reintentará."


def _build_save_key(sample_id):
    return f"save-sample-{sample_id or 'new'}"


def _build_steps(current):
    row = widgets.BoxLayout(size_hint_y=None, height=dp(30), spacing=dp(6))
    for index, name in enumerate(samples.STEP_NAMES):
        bar = widgets.Stack(gap=4)
        line = widgets.BoxLayout(size_hint_y=None, height=dp(4))
        widgets.paint(line, "accent" if index <= current else "border", None, 2)
        bar.add_widget(line)
        bar.add_widget(widgets.Text(name, 12, "text" if index == current else "muted",
                                    "RobotoMedium" if index == current else "Roboto"))
        row.add_widget(bar)
    return row
