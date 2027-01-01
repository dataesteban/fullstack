"""Módulos administrativos: clientes, usuarios, parámetros y encargados (campos en core.modules)."""

import customtkinter as ctk

from h2olab.core import modules, notices, roles
from h2olab.core.formats import fold_text, format_number

from .. import widgets
from ..table import Action, ChipSpec, Column, Table
from .base import View

DISABLED = 1
NARROW_FORM = 800
ADMIN_ONLY = "Solo un administrador puede cambiar esa cuenta."
# (campo, ancho, prioridad) de las columnas de cada módulo
_COLUMNS = {
    "clientes": (("documento", 96, 7), ("NombreCompleto", 160, 9), ("Genero", 76, 1), ("Correo", 160, 5),
                 ("Telefono", 90, 3)),
    "usuarios": (("name", 150, 9), ("email", 180, 8), ("Tipo_usuario", 130, 5), ("estado", 120, 7)),
    "parametros": (("Nom_parametro", 170, 9), ("Unidad_medida", 70, 4), ("metodo", 130, 2), ("minimo", 60, 7),
                   ("maximo", 60, 7), ("puntaje_irca", 60, 3)),
    "encargados": (("Nombre_completo", 160, 9), ("Cargo", 90, 6), ("Genero", 76, 1), ("Correo", 170, 5),
                   ("Telefono", 90, 3)),
}
_SHORT_TITLES = {"Unidad_medida": "Unidad", "puntaje_irca": "Puntaje", "NombreCompleto": "Nombre",
                 "Nombre_completo": "Nombre", "Tipo_usuario": "Rol", "estado": "Estado"}


class RecordListView(View):

    def start(self):
        self.module = modules.MODULES[self.params["module"]]
        self.title = self.module.title
        self.section = self.module.path
        self.search = self.params.get("search", "")
        toolbar = self.build_page(self.title)
        self.new_button = widgets.Button(toolbar, f"Crear {self.module.singular}",
                                         lambda: self.window.navigate("record_form", module=self.module.path),
                                         "primary", "plus")
        self.new_button.pack()
        self.load(lambda: self.ctx.api.list_records(self.module.path), self._show)

    def apply_search(self, text):
        self.search = self.params["search"] = text
        if self.loaded:
            self.table.show_page(0)
            self._render()

    def _show(self, records):
        self.records = records
        self.table = self.add(Table(self.page, self._build_columns(), self._actions, "No hay registros que coincidan."))
        self._render()

    def _render(self):
        needle = fold_text(self.search.strip())
        self.table.set_rows([record for record in self.records if needle in fold_text(
            f"{record.get(self.module.title_key)} {modules.describe_record(self.module, record)}")])

    def _build_columns(self):
        fields = {field.name: field for field in self.module.fields}
        columns = []
        for name, width, priority in _COLUMNS[self.module.path]:
            title = _SHORT_TITLES.get(name) or fields[name].label
            columns.append(Column(title, self._reader(name, fields.get(name)), width, priority))
        return tuple(columns)

    def _reader(self, name, field):
        if name == "estado":
            return lambda record: (ChipSpec("Deshabilitado", "account-off-outline", "high")
                                   if int(record.get("estado") or 0) == DISABLED
                                   else ChipSpec("Activo", "account-check-outline", "none"))
        if name == "Tipo_usuario":
            return lambda record: roles.ROLE_NAMES.get(int(record[name]), "")
        options = dict(field.options) if field.kind == "choice" else {}

        def read(record):
            value = record.get(name)
            if value in (None, ""):
                return ""
            return format_number(value) if field.kind == "decimal" else options.get(value, value)

        return read

    def _actions(self, record):
        record_id = record[self.module.id_key]
        name = str(record.get(self.module.title_key) or "")
        is_user = self.module is modules.USERS
        if is_user and not roles.can_manage_account(self.ctx.user, record):
            return [Action("locked", ADMIN_ONLY, "lock-outline",
                           lambda: self.window.notify(notices.Notice(notices.RULE, ADMIN_ONLY)), "muted")]
        actions = [Action("edit", f"Editar {name}", "pencil-outline",
                          lambda: self.window.navigate("record_form", module=self.module.path, record=record))]
        deletable = not modules.is_protected_parameter(self.module, record)
        if is_user:
            deletable = roles.can_disable_or_delete(self.ctx.user, record)
            if deletable:
                disabled = int(record.get("estado") or 0) == DISABLED
                actions.append(Action("toggle", f"{'Habilitar' if disabled else 'Deshabilitar'} a {name}",
                                      "account-check-outline" if disabled else "account-off-outline",
                                      lambda: self.toggle(record, disabled)))
        if deletable:
            actions.append(Action("delete", f"Eliminar {name}", "trash-can-outline",
                                  lambda: self.delete(record_id, name), "danger"))
        return actions

    def toggle(self, record, disabled):
        verb = "Habilitar" if disabled else "Deshabilitar"

        def apply():
            def done(saved):
                record.update(saved)
                self.window.succeed(notices.SAVED)
                if self.alive:
                    self._render()

            self.request(lambda: self.ctx.api.set_user_status(record["id"], 0 if disabled else DISABLED), done,
                         key=f"status:{record['id']}")

        self.window.confirm(f"¿{verb} el usuario?", f"{verb} a {record['name']}.", verb, apply, danger=not disabled)

    def delete(self, record_id, name):
        def forget():
            self.records = [r for r in self.records if r[self.module.id_key] != record_id]
            self._render()

        self.confirm_delete(f"¿Eliminar el {self.module.singular}?", f"Se eliminará {name}. No se puede deshacer.",
                            f"{self.module.path}:{record_id}",
                            lambda: self.ctx.api.delete_record(self.module.path, record_id), forget)


class RecordFormView(View):

    def start(self):
        self.module = modules.MODULES[self.params["module"]]
        self.record = self.params.get("record")
        self.section = self.module.path
        self.title = f"{'Editar' if self.record else 'Crear'} {self.module.singular}"
        self.build_page(self.title, back=self._leave)
        self.form = modules.list_form_fields(self.module, self.ctx.user, self.record)
        self.values = {field.name: self._read(field) for field in self.form}
        self._build()
        self.loaded = True
        self.dirty = False

    def _leave(self):
        self.window.navigate("records", module=self.module.path)

    def _read(self, field):
        if self.record is None or field.kind == "password":
            return ""
        value = self.record.get(field.name)
        if value is None:
            return ""
        return value if field.kind == "choice" else str(value)

    def _build(self):
        protected = modules.is_protected_parameter(self.module, self.record)
        panel = self.add(widgets.Panel(self.page))
        if protected:
            widgets.Text(panel, "Parámetro de la Resolución 2115: no se elimina ni cambia su puntaje o columna.", 13,
                         "muted").pack(fill="x", padx=16, pady=(12, 0))
        grid = ctk.CTkFrame(panel, fg_color="transparent")
        grid.pack(fill="x", padx=10, pady=10)
        self._grid = grid
        self._columns = None
        for field in self.form:
            locked = protected and field.name in modules.LOCKED_PARAMETER_FIELDS
            self.fields[field.name] = self._build_field(grid, field, locked)
        actions = ctk.CTkFrame(panel, fg_color="transparent")
        actions.pack(fill="x", padx=16, pady=(0, 14))
        self.save_button = widgets.Button(actions, "Guardar", self.save, "primary", "check")
        self.save_button.pack(side="right")
        widgets.Button(actions, "Cancelar", self._leave).pack(side="right", padx=8)
        self.reflow_now()
        self.after_idle(self.fields[self.form[0].name].focus)

    def reflow(self, width):
        columns = 1 if width < NARROW_FORM else 2
        if columns == self._columns:
            return
        self._columns = columns
        for column in range(2):
            used = column < columns
            self._grid.columnconfigure(column, weight=int(used), uniform="field" if used else "")
        for index, field in enumerate(self.form):
            self.fields[field.name].grid(row=index // columns, column=index % columns, sticky="new", padx=6, pady=4)

    def _build_field(self, parent, field, locked):
        label = field.label + ("" if field.required else " (opcional)")
        value = self.values[field.name]
        if field.kind == "choice" and not locked:
            options = list(field.options) if field.required else [("", "Sin definir")] + list(field.options)
            return widgets.SelectField(parent, label, options, value,
                                       lambda chosen: self._change(field.name, chosen), self.window.choose)
        widget = widgets.Field(parent, label, value, readonly=locked, password=field.kind == "password",
                               on_change=lambda text: self._change(field.name, text))
        widget.entry.bind("<Return>", lambda _e: self.save(), add="+")
        return widget

    def _change(self, name, value):
        self.values[name] = value
        self.dirty = True
        self.fields[name].set_error("")

    def save(self):
        if self.locked:
            return
        missing = modules.find_missing(self.form, self.values)
        if missing:
            self.mark_fields(missing)
            self.window.notify(notices.Notice(notices.VALIDATION, notices.CHECK_FIELDS))
            return
        payload = modules.build_payload(self.form, self.values)
        record_id = self.record[self.module.id_key] if self.record else None
        self.request(lambda: self.ctx.api.save_record(self.module.path, payload, record_id), self._finish,
                     key=f"save-record:{self.module.path}:{record_id or id(self)}", button=self.save_button,
                     on_error=self.reject_fields)

    def _finish(self, saved):
        self.window.succeed(notices.SAVED)
        self._update_own_account(saved)
        if self.alive:
            self.dirty = False
            self._leave()

    def _update_own_account(self, saved):
        """Si alguien edita su propia cuenta, la barra superior muestra los datos nuevos."""
        if self.module is modules.USERS and saved and saved.get("id") == self.ctx.user["id"]:
            self.ctx.session.update_user(saved)
            self.window.shell.show_identity()
