"""Por enviar: lo guardado en el teléfono, con su estado."""

from datetime import date, datetime

from ...core import roles
from ...offline.store import REJECTED
from .. import widgets
from ..context import can_discard_other_accounts, describe_other_accounts
from .base import Screen

CONFLICT, FORBIDDEN = 409, 403


class QueueScreen(Screen):
    title = "Por enviar"
    tab = "queue"

    def build(self):
        self.render()
        return self.page

    def render(self):
        """Se vuelve a llamar cada vez que cambia lo guardado; no consulta al servidor."""
        self.page.body.clear_widgets()
        queue = self.ctx.queue
        items = queue.list_items()
        damaged = queue.count_damaged()
        if damaged:
            self.page.add(widgets.Panel(widgets.Text(
                f"Muestras guardadas que no se pudieron leer: {damaged}. El archivo se conservó aparte.",
                14, "high"), fill="high_bg", border="high"))
        self._add_other_accounts()
        if not items:
            self.page.add(widgets.EmptyState("Todo está enviado.", "cloud-check-outline"))
            if roles.is_admin(self.ctx.user):
                self.page.add(widgets.ThemedButton("Registrar muestra", lambda: self.ctx.nav.open("sample_form"),
                                                   "plus", "primary", "new-sample"))
            return
        self.page.add(widgets.Text(
            "Guardadas en este teléfono. Se envían una sola vez cuando hay conexión, con la app abierta.",
            14, "muted"))
        self.page.add(widgets.ListPanel([self._make_row(index, item) for index, item in enumerate(items)]))
        button = widgets.ThemedButton("Enviar ahora", lambda: queue.flush(manual=True), "cloud-upload-outline",
                                      "primary", "send-queue")
        if queue.sending_key:
            button.set_busy(True, "Enviando...")
        self.page.add(button)

    def _add_other_accounts(self):
        count = len(self.ctx.queue.list_other_accounts())
        if not count:
            return
        self.page.add(widgets.Panel(widgets.Text(describe_other_accounts(count, self.ctx.user), 14, "high"),
                                    fill="high_bg", border="high"))
        if can_discard_other_accounts(self.ctx.user):
            self.page.add(widgets.ThemedButton("Descartar las de otra cuenta", self._confirm_discard_others,
                                               "trash-can-outline", "danger", "discard-others"))

    def _confirm_discard_others(self):
        self.confirm("¿Descartar las muestras de otra cuenta?",
                     "Su dueño todavía podría ingresar y enviarlas. Si las descarta se pierden.",
                     "Descartar", self.ctx.queue.discard_other_accounts, danger=True)

    def _make_row(self, index, item):
        form = item["form"]
        name = form["client_name"] or form["data"].get("NombreCompleto") or f"Documento {form['data']['documento']}"
        sending = item["key"] == self.ctx.queue.sending_key
        discard = None
        if not sending:
            discard = widgets.IconButton("trash-can-outline", lambda: self._confirm_discard(item), "danger",
                                         f"discard-{index}")
        subtitle = f"{form['data']['punto_muestreo']}, {_describe_capture(item['captured_at'])}"
        return widgets.ListRow(name, subtitle, self._build_state(index, item, sending), trailing=discard,
                               test_id=f"queued-{index}")

    def _build_state(self, index, item, sending):
        if item["state"] != REJECTED:
            label, icon = ("Enviando", "cloud-upload-outline") if sending else ("Por enviar", "clock-outline")
            chip = widgets.Chip(label, icon, "pending")
            if sending or not item["error"]:
                return chip
            return widgets.Stack(chip, widgets.Text(item["error"], 13, "danger"), gap=6)
        reasons = "\n".join(item["fields"].values()) or item["error"]
        state = widgets.Stack(widgets.Text(f"Rechazada: {reasons}", 13, "danger"), gap=6)
        action = self._build_action(index, item)
        if action:
            state.add_widget(action)
        return state

    def _build_action(self, index, item):
        if not roles.is_admin(self.ctx.user):
            return None
        key = item["key"]
        if item["status"] == CONFLICT:
            return widgets.ThemedButton("Guardar como nueva", lambda: self._save_as_new(item), "content-copy",
                                        test_id=f"as-new-{index}")
        if item["status"] == FORBIDDEN:
            return widgets.ThemedButton("Volver a intentar", lambda: self.ctx.queue.retry(key), "refresh",
                                        test_id=f"retry-{index}")
        return widgets.ThemedButton("Corregir", lambda: self.ctx.nav.open("sample_form", queued=key),
                                    "pencil-outline", test_id=f"fix-{index}")

    def _save_as_new(self, item):
        self.ctx.queue.save_as_new(item["key"])

    def _confirm_discard(self, item):
        self.confirm("¿Descartar la muestra?", "Todavía no se ha confirmado en el servidor. Se perderá.",
                     "Descartar", lambda: self.ctx.queue.discard(item["key"]), danger=True)


def _describe_capture(captured_at):
    moment = datetime.fromisoformat(captured_at)
    day = "" if moment.date() == date.today() else f"el {moment:%d/%m} "
    return f"guardada {day}a las {moment:%H:%M}"
