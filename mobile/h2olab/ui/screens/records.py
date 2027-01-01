"""Módulos administrativos: clientes, usuarios, parámetros y encargados."""

from kivy.metrics import dp

from ...core import modules, notices, roles
from ...core.formats import fold_text
from .. import widgets
from ..dialogs import OptionDialog
from .base import Screen, fill_list

DISABLED = 1
NOT_SET = ("", "Sin definir")


class RecordListScreen(Screen):
    tab = "more"
    has_back = True

    def __init__(self, ctx, params):
        super().__init__(ctx, params)
        self.module = modules.MODULES[params["module"]]
        self.title = self.module.title

    def list_actions(self):
        return [("plus", lambda: self.ctx.nav.open("record_form", module=self.module.path), "new-record")]

    def on_enter(self):
        self.load(lambda: self.ctx.api.list_records(self.module.path), self._show)

    def _show(self, records):
        self._records = records
        self.page.add(widgets.TextField("Buscar", self.params.get("search", ""), on_change=self._search,
                                        test_id="search"))
        self.list = widgets.Stack(gap=10)
        self.page.add(self.list)
        self._draw()

    def _search(self, text):
        self.params["search"] = text
        self.schedule_search(self._draw)

    def _draw(self):
        needle = fold_text(self.params.get("search", "").strip())
        found = [record for record in self._records
                 if needle in fold_text(f"{record.get(self.module.title_key)} "
                                        f"{modules.describe_record(self.module, record)}")]
        fill_list(self.list, found, self._make_row, "No hay registros.")

    def _make_row(self, record):
        record_id = record[self.module.id_key]
        name = str(record.get(self.module.title_key) or "")
        details = modules.describe_record(self.module, record)
        is_user = self.module is modules.USERS
        disabled = is_user and int(record.get("estado") or 0) == DISABLED
        if is_user and not roles.can_manage_account(self.ctx.user, record):
            return widgets.ListRow(name, f"{details}. Solo un administrador puede cambiarlo.",
                                   trailing=widgets.Icon("lock-outline", 20, "muted"),
                                   test_id=f"record-{record_id}")
        chip = widgets.Chip("Deshabilitado", "account-off-outline", "high") if disabled else None
        return widgets.ListRow(
            name, details, self._follow_row(record_id) or chip,
            lambda: self._edit(record),
            trailing=self._build_tools(record, disabled), test_id=f"record-{record_id}")

    def _follow_row(self, record_id):
        """Marca la fila que se está enviando y actualiza la lista cuando el servidor responda."""
        pending = ((f"status-{record_id}", "Guardando...", "clock-outline"),
                   (self._build_delete_key(record_id), "Eliminando...", "trash-can-outline"))
        for key, label, icon in pending:
            if self.follow(key, lambda _result: self.ctx.nav.refresh()):
                return widgets.Chip(label, icon, "pending")
        return None

    def _build_delete_key(self, record_id):
        return f"delete-{self.module.path}-{record_id}"

    def _edit(self, record):
        self.ctx.nav.open("record_form", module=self.module.path, record=record)

    def _build_tools(self, record, disabled):
        record_id = record[self.module.id_key]
        tools = widgets.BoxLayout(size_hint=(None, None), height=dp(48))
        tools.bind(minimum_width=tools.setter("width"))
        is_user = self.module is modules.USERS
        if is_user and roles.can_disable_or_delete(self.ctx.user, record):
            icon = "account-check-outline" if disabled else "account-off-outline"
            tools.add_widget(widgets.IconButton(icon, lambda: self._toggle(record, disabled),
                                                test_id=f"toggle-{record_id}"))
        tools.add_widget(widgets.IconButton("pencil-outline", lambda: self._edit(record),
                                            test_id=f"edit-{record_id}"))
        deletable = not modules.is_protected_parameter(self.module, record)
        if is_user:
            deletable = roles.can_disable_or_delete(self.ctx.user, record)
        if deletable:
            tools.add_widget(widgets.IconButton("trash-can-outline", lambda: self._delete(record), "danger",
                                                f"delete-{record_id}"))
        return tools

    def _toggle(self, record, disabled):
        action = "Habilitar" if disabled else "Deshabilitar"

        def apply():
            sent = self.submit(f"status-{record['id']}",
                               lambda: self.ctx.api.set_user_status(record["id"], 0 if disabled else DISABLED),
                               lambda _record: self.ctx.nav.refresh(),
                               committed=lambda _record: self.ctx.notifier.succeed(notices.SAVED))
            if sent:
                self._draw()
            else:
                self.ctx.notifier.show(notices.Notice(
                    notices.RULE, "Ya se está guardando ese cambio. Espere la respuesta."))

        self.confirm(f"¿{action} el usuario?", f"{action} a {record['name']}.", action, apply,
                     danger=not disabled)

    def _delete(self, record):
        record_id = record[self.module.id_key]
        self.confirm_delete(
            f"¿Eliminar el {self.module.singular}?",
            f"Se eliminará {record.get(self.module.title_key)}. No se puede deshacer.",
            self._build_delete_key(record_id),
            lambda: self.ctx.api.delete_record(self.module.path, record_id),
            lambda: self.ctx.nav.refresh(), on_sent=self._draw)


class RecordFormScreen(Screen):
    tab = None
    has_back = True
    locks_fields = True

    def __init__(self, ctx, params):
        super().__init__(ctx, params)
        self.module = modules.MODULES[params["module"]]
        self.record = params.get("record")
        self.title = f"{'Editar' if self.record else 'Crear'} {self.module.singular}"
        self.form = modules.list_form_fields(self.module, ctx.user, self.record)
        self.values = {field.name: self._read(field) for field in self.form}
        self.fields = {}
        self._dirty = False

    def _read(self, field):
        if self.record is None or field.kind == "password":
            return ""
        value = self.record.get(field.name)
        if value is None:
            return ""
        return value if field.kind == "choice" else str(value)

    def _build_save_key(self):
        record_id = self.record[self.module.id_key] if self.record else "new"
        return f"save-{self.module.path}-{record_id}"

    def build(self):
        sending = self.ctx.outbox.find(self._build_save_key())
        if sending:
            self.values = dict(sending.snapshot)
        protected = modules.is_protected_parameter(self.module, self.record)
        if protected:
            self.page.add(widgets.Text(
                "Parámetro de la Resolución 2115: no se elimina ni cambia su puntaje o columna.", 13, "muted"))
        for field in self.form:
            locked = protected and field.name in modules.LOCKED_PARAMETER_FIELDS
            self.fields[field.name] = self._build_field(field, locked)
            self.page.add(self.fields[field.name])
        self.button = widgets.ThemedButton("Guardar", self.save, "check", "primary", "save-record")
        self.page.add(self.button)
        self.follow(self._build_save_key(), self._leave_saved, self._reject, self.button)
        return self.page

    def handle_back(self):
        if not self._dirty:
            return False
        self.confirm("¿Salir sin guardar?", "Se perderá lo que escribió.", "Salir", self._leave)
        return True

    def _leave(self):
        self._dirty = False
        self.ctx.nav.back()

    def _build_field(self, field, locked):
        label = field.label + ("" if field.required else " (opcional)")
        if field.kind == "choice" and not locked:
            return self._build_choice(field, label)
        keyboard = {"integer": "number", "decimal": "tel", "email": "mail"}.get(field.kind, "text")
        return widgets.TextField(label, self.values[field.name], keyboard=keyboard, readonly=locked,
                                 password=field.kind == "password", test_id=field.name,
                                 on_change=lambda text: self._change(field.name, text))

    def _build_choice(self, field, label):
        options = list(field.options) if field.required else [NOT_SET] + list(field.options)

        def caption(value):
            return next((text for key, text in options if str(key) == str(value) and value != ""), "")

        def choose(value):
            self._change(field.name, value)
            picker.show(caption(value))

        picker = widgets.PickerField(
            label, caption(self.values[field.name]), "menu-down",
            lambda: OptionDialog(field.label, options, self.values[field.name], choose).open(),
            test_id=field.name)
        return picker

    def _change(self, name, value):
        self.values[name] = value
        self._dirty = True
        self.fields[name].set_error("")

    def save(self):
        missing = modules.find_missing(self.form, self.values)
        if missing:
            for name, box in self.fields.items():
                box.set_error(missing.get(name, ""))
            self.ctx.notifier.show(notices.Notice(notices.VALIDATION, notices.CHECK_FIELDS))
            return
        payload = modules.build_payload(self.form, self.values)
        record_id = self.record[self.module.id_key] if self.record else None
        # Ya enviado: salir no pierde nada
        self._dirty = False
        self.submit(self._build_save_key(),
                    lambda: self.ctx.api.save_record(self.module.path, payload, record_id),
                    self._leave_saved, self._reject, committed=self._announce_saved,
                    snapshot=dict(self.values), button=self.button)

    def _announce_saved(self, saved):
        self.ctx.notifier.succeed(notices.SAVED)
        # Si alguien edita su propia cuenta, la sesión muestra los datos nuevos
        if self.module is modules.USERS and saved and saved.get("id") == self.ctx.user["id"]:
            self.ctx.apply_profile(saved)

    def _leave_saved(self, _saved):
        self._dirty = False
        self.ctx.nav.back()

    def _reject(self, error):
        self._dirty = True
        if error.fields:
            self.show_field_errors(self.fields, error)
        else:
            self.ctx.report_error(error)
