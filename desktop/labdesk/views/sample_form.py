"""Registrar o editar una muestra, por secciones como en la web."""

import uuid

import customtkinter as ctk

from h2olab.core import notices, samples
from h2olab.core.errors import ApiError
from h2olab.core.samples import MAX_DOCUMENT, OPTIONAL_FIELDS, SAMPLE_TYPES, SampleDraft

from .. import dates, theme, widgets
from .base import View

LOOKUP_DELAY_MS = 600
NARROW_FORM = 900
_DATE_FIELDS = ("fecha_muestreo", "fecha_rrecepcion")
_TIME_FIELDS = ("hora_muestreo", "hora_rrecepcion")
# (sección, [(campo, etiqueta, columnas que ocupa)])
_SECTIONS = (
    ("Cliente", [("documento", "Documento", 1), ("NombreCompleto", "Nombre del cliente", 2)]),
    ("Muestra", [("tipo_muestra", "Tipo", 1), ("punto_muestreo", "Punto de muestreo", 3),
                 ("fecha_muestreo", "Fecha de muestreo (DD/MM/AAAA)", 1), ("hora_muestreo", "Hora de muestreo", 1),
                 ("fecha_rrecepcion", "Fecha de recepción (DD/MM/AAAA)", 1),
                 ("hora_rrecepcion", "Hora de recepción", 1)]),
    ("Lugar", [("id_departamento", "Departamento", 1), ("id_municipio", "Municipio", 1), ("direccion", "Dirección", 2),
               ("latitud", "Latitud", 1), ("longitud", "Longitud", 1), ("altitud", "Altitud (m)", 1)]),
    ("Datos de campo (opcionales)", [(name, label, 4 if name == "Observaciones" else 1)
                                     for name, label in OPTIONAL_FIELDS]),
)


def _is_document(text):
    return text.isascii() and text.isdigit() and 0 < int(text) <= MAX_DOCUMENT


class SampleFormView(View):
    section = "samples"

    def start(self):
        self.sample_id = self.params.get("sample_id")
        self.title = f"Editar muestra #{self.sample_id}" if self.sample_id else "Registrar muestra"
        self.build_page(self.title, back=self._leave)
        self._lookup = None
        # La misma clave al reintentar evita que un envío tardío cree otra muestra
        self.send_key = str(uuid.uuid4())
        self.load(self._fetch, self._show)

    def _leave(self):
        self.window.navigate("samples")

    def _fetch(self):
        api = self.ctx.api
        departments = api.list_departments()
        if self.sample_id:
            draft = SampleDraft.create_from_sample(api.get_sample(self.sample_id))
            draft.sample_id = self.sample_id
        else:
            draft = SampleDraft.create_new(self.ctx.settings.last_place)
        department = draft.data["id_departamento"]
        municipalities = api.list_municipalities(department) if department else []
        return draft, departments, municipalities

    # Construcción

    def _show(self, data):
        self.draft, departments, municipalities = data
        self._departments = [(d["id_departamento"], d["DepNombre"]) for d in departments]
        self._municipalities = [(m["id_municipio"], m["CiuNombre"]) for m in municipalities]
        self._grids = []
        self._columns = None
        panel = self.add(widgets.Panel(self.page))
        for title, fields in _SECTIONS:
            widgets.Text(panel, title, 16, weight="medium", wrap=False).pack(fill="x", padx=16, pady=(12, 2))
            grid = ctk.CTkFrame(panel, fg_color="transparent")
            grid.pack(fill="x", padx=10, pady=(0, 4))
            self._grids.append((grid, fields))
            for name, label, _span in fields:
                self.fields[name] = self._build_field(grid, name, label)
        actions = ctk.CTkFrame(panel, fg_color="transparent")
        actions.pack(fill="x", padx=16, pady=14)
        self.save_button = widgets.Button(actions, "Guardar cambios" if self.sample_id else "Guardar muestra",
                                          self.save, "primary", "check")
        self.save_button.pack(side="right")
        widgets.Button(actions, "Cancelar", self._leave).pack(side="right", padx=8)
        self.reflow_now()
        self._show_client()
        if self.sample_id:
            self._look_up_client()
        self.dirty = False
        self.after_idle(self.fields["documento"].focus)

    def reflow(self, width):
        columns = 2 if width < NARROW_FORM else 4
        if columns == self._columns:
            return
        self._columns = columns
        for grid, fields in self._grids:
            for column in range(4):
                used = column < columns
                grid.columnconfigure(column, weight=int(used), uniform="field" if used else "")
            self._place_fields(grid, fields, columns)

    def _place_fields(self, grid, fields, columns):
        row = column = 0
        for name, _label, span in fields:
            span = min(span, columns)
            if column + span > columns:
                row, column = row + 1, 0
            self.fields[name].grid(row=row, column=column, columnspan=span, sticky="new", padx=6, pady=4)
            column += span

    def _build_field(self, parent, name, label):
        value = self.draft.data.get(name)
        if name in ("tipo_muestra", "id_departamento", "id_municipio"):
            options = {"tipo_muestra": [(t, t) for t in SAMPLE_TYPES], "id_departamento": self._departments,
                       "id_municipio": self._municipalities}[name]
            return widgets.SelectField(parent, label, options, value, lambda chosen: self._choose(name, chosen),
                                       self.window.choose)
        if name in _DATE_FIELDS:
            value = dates.show_date(value)
        field = widgets.Field(parent, label, "" if value is None else value,
                              on_change=lambda text: self._change(name, text))
        field.entry.bind("<Return>", lambda _e: self.save(), add="+")
        if name == "documento":
            field.entry.bind("<FocusOut>", lambda _e: self._look_up_client(), add="+")
        return field

    # Cambios

    def _change(self, name, text):
        self.dirty = True
        self.fields[name].set_error("")
        if name != "documento":
            return
        self.draft.set_value(name, text.strip())
        self._show_client()
        if self._lookup:
            self.after_cancel(self._lookup)
        self._lookup = self.after(LOOKUP_DELAY_MS, self._look_up_client)

    def _choose(self, name, value):
        self.dirty = True
        self.draft.set_value(name, value)
        if name != "id_departamento":
            return
        self.fields["id_municipio"].set_options([])

        def show(found):
            if self.draft.data["id_departamento"] == value:
                self.fields["id_municipio"].set_options(
                    [(m["id_municipio"], m["CiuNombre"]) for m in found], self.draft.data["id_municipio"])

        self.request(lambda: self.ctx.api.list_municipalities(value), show)

    def _look_up_client(self):
        document = str(self.draft.data["documento"])
        if not self.loaded and not self.sample_id:
            return
        if not _is_document(document) or document == self.draft.checked_document:
            return

        def show(name):
            if self.alive:
                self.draft.set_client(document, name)
                self._show_client()

        self.request(lambda: self.ctx.api.find_client_name(document), show, key=f"client-{document}", quiet=True)

    def _show_client(self):
        """El nombre solo se escribe para un cliente nuevo; el registrado se muestra."""
        field = self.fields["NombreCompleto"]
        if self.draft.client_name is not None:
            was_dirty = self.dirty
            field.set(self.draft.client_name)
            field.entry.configure(state="readonly", fg_color=theme.color("surface2"))
            field.set_note("Cliente registrado.")
            self.dirty = was_dirty
            return
        if field.entry.cget("state") == "readonly":
            field.entry.configure(state="normal", fg_color=theme.color("surface"))
            was_dirty = self.dirty
            field.set("")
            self.dirty = was_dirty
        field.set_note("Cliente nuevo: escriba su nombre." if self.draft.is_new_client
                       else "Si el documento ya existe, el nombre se llena solo.")

    # Guardar

    def save(self):
        if not self.loaded or self.locked:
            return
        errors = self._collect()
        for step in (samples.STEP_CLIENT, samples.STEP_PLACE, samples.STEP_CONFIRM):
            for name, message in self.draft.validate_step(step).items():
                errors.setdefault(name, message)
        self.mark_fields(errors)
        if errors:
            self.window.notify(notices.Notice(notices.VALIDATION, notices.CHECK_FIELDS))
            return
        key = f"save-sample:{self.sample_id or self.send_key}"
        self.request(self._send, self._finish, key=key, button=self.save_button, on_error=self._reject)

    def _collect(self):
        """Pasa lo escrito al borrador y devuelve las fechas y horas mal escritas."""
        errors = {}
        for name, field in self.fields.items():
            text = str(field.get() if field.get() is not None else "").strip()
            if name in ("id_departamento", "id_municipio"):
                continue
            if name in _DATE_FIELDS:
                text = dates.parse_date(text) or errors.setdefault(name, dates.DATE_ERROR)
            elif name in _TIME_FIELDS:
                text = dates.parse_time(text) or errors.setdefault(name, dates.TIME_ERROR)
            self.draft.data[name] = text
        return errors

    def _send(self):
        document = str(self.draft.data["documento"])
        # Si se guarda antes de que llegue la consulta del documento, se hace aquí
        if document != self.draft.checked_document:
            self.draft.set_client(document, self.ctx.api.find_client_name(document))
        if self.draft.is_new_client and not self.draft.data["NombreCompleto"]:
            raise ApiError(notices.CHECK_FIELDS, 422, {"NombreCompleto": "Este cliente es nuevo: escriba su nombre."})
        return self.ctx.api.save_sample(self.draft.build_payload(), self.sample_id, self.send_key)

    def _finish(self, _saved):
        data = self.draft.data
        self.ctx.settings.save_last_place(data["id_departamento"], data["id_municipio"])
        self.window.succeed(notices.SAVED)
        if self.alive:
            self.dirty = False
            self.window.navigate("samples", filter=samples.FILTER_ALL if self.sample_id else samples.FILTER_PENDING)

    def _reject(self, error):
        self._show_client()
        self.reject_fields(error)
