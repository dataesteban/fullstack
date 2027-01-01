"""Lo común a las pantallas: encabezado, carga sin congelar, envíos y errores por campo."""

import tkinter

import customtkinter as ctk

from h2olab.core import notices

from .. import theme, widgets

LOADING = "Cargando…"
STILL_SENDING = "Ya se está enviando. Espere un momento."


class View(ctk.CTkFrame):
    title = ""
    section = None

    def __init__(self, parent, window, route, params):
        super().__init__(parent, fg_color=theme.color("bg"), corner_radius=0)
        self.window = window
        self.ctx = window.ctx
        self.route = route
        self.params = dict(params)
        self.fields = {}
        self.loaded = False
        self.dirty = False
        # Tras un 403 lo escrito queda a la vista, pero no se puede enviar
        self.locked = False
        self._generation = window.ctx.session.generation
        self.head = None
        self.page = None
        tkinter.Misc.bind(self, "<Configure>", self._on_configure, add="+")

    def reflow(self, width):
        """Acomoda la pantalla al ancho disponible sin reconstruir los campos."""

    def reflow_now(self):
        self.reflow(self.winfo_width() / theme.get_scale(self))

    def _on_configure(self, event):
        if self.loaded and event.width > 1:
            self.reflow(event.width / theme.get_scale(self))

    def start(self):
        """Construye la pantalla; la llama la ventana."""
        raise NotImplementedError

    @property
    def alive(self):
        return self.winfo_exists() and self.window.view is self and self._generation == self.ctx.session.generation

    def build_page(self, title, back=None):
        """Encabezado fijo y contenido con desplazamiento. Devuelve la barra de acciones."""
        self.head = ctk.CTkFrame(self, fg_color="transparent")
        self.head.pack(fill="x", padx=20, pady=(14, 6))
        if back:
            widgets.IconButton(self.head, "arrow-left", "Volver", back).pack(side="left", padx=(0, 6))
        self.heading = widgets.Text(self.head, title, 22, weight="medium", wrap=False)
        self.heading.pack(side="left")
        toolbar = ctk.CTkFrame(self.head, fg_color="transparent", width=1, height=1)
        toolbar.pack(side="right")
        self.page = ctk.CTkScrollableFrame(self, fg_color="transparent", corner_radius=0)
        self.page.pack(fill="both", expand=True, padx=(12, 4), pady=(0, 6))
        return toolbar

    def add(self, widget, **options):
        options.setdefault("fill", "x")
        options.setdefault("padx", 8)
        options.setdefault("pady", 6)
        widget.pack(**options)
        return widget

    def load(self, fetch, show):
        """Pide los datos fuera del hilo de la ventana; si falla ofrece reintentar."""
        waiting = self.add(widgets.Text(self.page, LOADING, 14, "muted", wrap=False))

        def done(data, error):
            if not self.alive:
                return
            waiting.destroy()
            if error:
                self._show_load_failure(error, fetch, show)
                return
            self.window.set_online(True)
            show(data)
            self.loaded = True

        self.ctx.tasks.run(fetch, done)

    def _show_load_failure(self, error, fetch, show):
        self.ctx.report_error(error)
        if not self.alive:
            return
        box = self.add(ctk.CTkFrame(self.page, fg_color="transparent"), pady=24)
        widgets.Text(box, notices.describe_error(error).message, 14, "muted").pack(fill="x")

        def retry():
            box.destroy()
            self.load(fetch, show)

        self.retry_button = widgets.Button(box, "Reintentar", retry, icon="refresh")
        self.retry_button.pack(anchor="w", pady=10)

    def request(self, work, done, key=None, button=None, on_error=None, quiet=False):
        """Envío al servidor. Con la misma clave (operación y registro) no se repite mientras está en curso,
        y se avisa; quiet es para las consultas que nadie pidió con un toque."""
        caption = button.cget("text") if button else None

        def deliver(result, error):
            if self._generation != self.ctx.session.generation:
                return
            if button is not None and button.winfo_exists():
                button.configure(state="normal", text=caption)
            if error is None:
                self.window.set_online(True)
                done(result)
            elif on_error and self.alive:
                on_error(error)
            else:
                self.ctx.report_error(error)

        started = self.ctx.tasks.run(work, deliver, key=key)
        if not started and not quiet:
            self.window.notify(notices.Notice(notices.RULE, STILL_SENDING))
        elif started and button is not None:
            button.configure(state="disabled", text="Espere…" if caption else "")
        return started

    def confirm_delete(self, title, message, key, work, after):
        def apply():
            def done(_result):
                self.window.succeed(notices.DELETED)
                if self.alive:
                    after()

            self.request(work, done, key=f"delete:{key}")

        return self.window.confirm(title, message, "Eliminar", apply, danger=True)

    def reject_fields(self, error):
        """Errores por campo del servidor o locales; lo que no tiene campo va en el aviso."""
        if not error.fields:
            if error.status == 403:
                self._lock()
            self.ctx.report_error(error)
            return
        shown = [name for name in error.fields if name in self.fields]
        self.mark_fields(error.fields)
        self.window.notify(notices.describe_error(error, shown))

    def _lock(self):
        self.locked = True
        button = getattr(self, "save_button", None)
        if button is not None and button.winfo_exists():
            button.configure(state="disabled")

    def mark_fields(self, errors):
        first = None
        for name, field in self.fields.items():
            field.set_error(errors.get(name, ""))
            if first is None and name in errors:
                first = field
        if first is not None:
            first.focus()
            self.after_idle(lambda: self._reveal(first))

    def _reveal(self, widget):
        if not widget.winfo_exists() or self.page is None:
            return
        canvas = self.page._parent_canvas
        total = self.page.winfo_height()
        offset = widget.winfo_rooty() - self.page.winfo_rooty()
        top, bottom = canvas.yview()
        if total and not top * total <= offset <= bottom * total - widget.winfo_height():
            canvas.yview_moveto(max(0, offset - 24) / total)

    def can_leave(self, proceed):
        if not self.dirty:
            proceed()
            return

        def discard():
            self.dirty = False
            proceed()

        self.window.confirm("¿Salir sin guardar?", "Se perderá lo que escribió.", "Salir", discard)

    def apply_search(self, _text):
        """Las pantallas con lista la filtran; las demás no hacen nada."""

    def empty_state(self, parent, message):
        return widgets.Text(parent, message, 14, "muted", wrap=False, anchor="center")
