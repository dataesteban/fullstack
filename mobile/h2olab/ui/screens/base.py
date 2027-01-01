"""Comportamiento común: peticiones, carga, errores por campo y confirmaciones."""

from kivy.clock import Clock
from kivy.metrics import dp
from kivy.uix.anchorlayout import AnchorLayout
from kivymd.uix.spinner import MDSpinner

from ...core import notices
from ...core.errors import ConnectionFailed
from .. import theme, widgets
from ..dialogs import ConfirmDialog
from ..outbox import Follower

PAGE_SIZE = 30
SEARCH_DELAY = 0.3


class Screen:
    """Una pantalla se crea cada vez que se muestra; su estado persistente va en la ruta."""

    title = ""
    tab = None
    has_back = False
    # Los formularios bloquean sus campos mientras se envían
    locks_fields = False

    def __init__(self, ctx, params):
        self.ctx = ctx
        self.params = params
        self.active = True
        self.page = widgets.Page()
        self._pending_search = None

    def build(self):
        return self.page

    def build_footer(self):
        return None

    def list_actions(self):
        """Iconos de la barra superior como (icono, acción, identificador)."""
        return []

    def on_enter(self):
        """Se llama cuando la pantalla ya está dibujada."""

    def handle_back(self):
        """True si la pantalla atiende el botón atrás."""
        return False

    def on_resume(self):
        """Se llama cuando la app vuelve a primer plano."""

    def dispose(self):
        self.active = False
        self._cancel_search()

    def schedule_search(self, draw):
        """Dibuja cuando la persona deja de escribir, no en cada tecla."""
        self._cancel_search()
        self._pending_search = Clock.schedule_once(lambda _dt: draw(), SEARCH_DELAY)

    def _cancel_search(self):
        if self._pending_search:
            self._pending_search.cancel()
            self._pending_search = None

    def request(self, work, on_success, button=None, on_error=None, busy_text="Guardando..."):
        """Consulta sin congelar la pantalla; si ya se salió, la respuesta se descarta."""
        generation = self.ctx.session.generation

        def done(result, error):
            if button:
                button.set_busy(False)
            if generation != self.ctx.session.generation or not self.active:
                return
            if error is None:
                self.ctx.shell.set_online(True)
                on_success(result)
            elif on_error:
                on_error(error)
            else:
                self.ctx.report_error(error)

        if button:
            button.set_busy(True, busy_text)
        self.ctx.tasks.run(work, done)

    def submit(self, key, work, on_success, on_error=None, committed=None, snapshot=None, button=None,
               busy_text="Guardando..."):
        """Escritura en el servidor, una a la vez por operación y registro (key).

        committed(resultado) corre siempre que el servidor confirme; on_success y on_error, en la pantalla que
        siga el envío si todavía está a la vista. Devuelve False si ya había un envío con esa clave.
        """
        outbox = self.ctx.outbox
        if not outbox.reserve(key, snapshot):
            return False
        self.follow(key, on_success, on_error, button, busy_text)
        outbox.send(key, work, committed)
        return True

    def follow(self, key, on_success, on_error=None, button=None, busy_text="Guardando..."):
        """Si hay un envío en curso con esa clave, esta pantalla espera su respuesta. Lo devuelve o None."""
        submission = self.ctx.outbox.find(key)
        if submission is None:
            return None
        self.set_sending(button, True, busy_text)
        submission.follower = Follower(self, button, on_success, on_error)
        return submission

    def set_sending(self, button, busy, busy_text="Guardando..."):
        """Estado de la pantalla mientras dura un envío."""
        if button:
            button.set_busy(busy, busy_text)
        if self.locks_fields:
            widgets.set_locked(self.page.body, busy)

    def load(self, work, show, area=None):
        """Muestra el indicador de carga y dibuja la respuesta, o permite reintentar.

        area es la parte de la pantalla que depende del servidor; sin ella, toda la pantalla.
        """
        area = area or self.page.body
        self.show_loading(area)

        def render(data):
            area.clear_widgets()
            show(data)

        def fail(error):
            area.clear_widgets()
            icon = "cloud-off-outline" if isinstance(error, ConnectionFailed) else "alert-circle-outline"
            area.add_widget(widgets.EmptyState(notices.describe_error(error).message, icon))
            area.add_widget(widgets.ThemedButton("Reintentar", lambda: self.load(work, show, area), "refresh",
                                                 test_id="retry"))
            self.ctx.report_error(error)

        self.request(work, render, on_error=fail)

    def show_loading(self, area):
        area.clear_widgets()
        holder = AnchorLayout(size_hint_y=None, height=dp(120))
        holder.add_widget(MDSpinner(size_hint=(None, None), size=(dp(36), dp(36)), active=True,
                                    color=theme.color("accent"), palette=[theme.color("accent")]))
        area.add_widget(holder)

    def show_field_errors(self, fields, error):
        """Pone cada mensaje bajo su campo y avisa lo que no tenga campo."""
        for name, box in fields.items():
            box.set_error(error.fields.get(name, ""))
        self.ctx.report_error(error, shown_fields=tuple(fields))

    def confirm_leaving_queue(self, action, on_confirm):
        """Cerrar la sesión no borra lo pendiente, pero deja de enviarse: se avisa cuánto hay."""
        count = len(self.ctx.queue.list_items())
        if not count:
            on_confirm()
            return
        noun = "muestra" if count == 1 else "muestras"
        self.confirm(f"Hay {count} {noun} por enviar",
                     "No se borran: siguen en este teléfono y se envían cuando vuelva a ingresar con esta cuenta.",
                     action, on_confirm)

    def confirm(self, title, message, confirm_text, on_confirm, danger=False):
        ConfirmDialog(title, message, confirm_text, on_confirm, danger).open()

    def confirm_delete(self, title, message, key, work, on_deleted, button=None, on_sent=None):
        def delete():
            sent = self.submit(key, work, lambda _result: on_deleted(),
                               committed=lambda _result: self.ctx.notifier.succeed(notices.DELETED),
                               button=button, busy_text="Eliminando...")
            if not sent:
                self.ctx.notifier.show(notices.Notice(notices.RULE, "Ya se está eliminando. Espere la respuesta."))
            elif on_sent:
                on_sent()

        self.confirm(title, message, "Eliminar", delete, danger=True)


def fill_list(container, items, make_row, empty_text, size=PAGE_SIZE):
    """Dibuja por tandas para que una lista larga no demore la pantalla."""
    container.clear_widgets()
    if not items:
        container.add_widget(widgets.EmptyState(empty_text))
        return
    container.add_widget(widgets.ListPanel([make_row(item) for item in items[:size]]))
    if len(items) > size:
        more = widgets.ThemedButton(f"Mostrar más ({len(items) - size})",
                              lambda: fill_list(container, items, make_row, empty_text, size + PAGE_SIZE),
                              test_id="show-more")
        container.add_widget(more)
