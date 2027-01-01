"""Maneja la ventana real con eventos de clic y teclado, y captura solo esa ventana."""

import ctypes
import os
import sys
import time
from pathlib import Path

DESKTOP = Path(__file__).resolve().parents[1]
for folder in (DESKTOP, DESKTOP.parent / "mobile"):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))

WAIT_SECONDS = 20


class Driver:
    def __init__(self, window, shots=None):
        self.window = window
        self.shots = Path(shots) if shots else None

    # Espera

    def pump(self, seconds=0.05):
        deadline = time.monotonic() + seconds
        while True:
            self.window.update()
            if time.monotonic() >= deadline:
                return
            time.sleep(0.01)

    def wait(self, condition, what="la condición", seconds=WAIT_SECONDS):
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            self.pump(0.03)
            try:
                if condition():
                    self.pump(0.1)
                    return
            except (AttributeError, KeyError):
                pass  # la pantalla todavía no está construida
        sys.stdout.reconfigure(encoding="utf-8")
        raise AssertionError(f"No llegó {what}. Aviso: {self.notice}. Pantalla: {self.route}")

    def wait_view(self, route):
        self.wait(lambda: self.route == route and self.view.loaded, f"la pantalla {route}")

    def wait_notice(self, text):
        self.wait(lambda: text in (self.notice or ""), f"el aviso {text!r}")

    @property
    def view(self):
        return self.window.view

    @property
    def route(self):
        return self.view.route if self.view else None

    @property
    def notice(self):
        current = self.window.notifier.current
        return current.message if current else None

    @property
    def dialog(self):
        from labdesk.feedback import Dialog
        return next((child for child in self.window.winfo_children() if isinstance(child, Dialog)), None)

    # Acciones

    def click(self, widget):
        """Clic de ratón sobre el widget, comprobando antes que está a la vista."""
        self.reveal(widget)
        self.assert_visible(widget)
        if hasattr(widget, "cget") and hasattr(widget, "_canvas"):
            assert widget.cget("state") != "disabled", "el botón está deshabilitado"
            target = widget._canvas
        else:
            target = widget
        target.event_generate("<Enter>")
        target.event_generate("<Button-1>", x=4, y=4)
        self.pump()
        if target.winfo_exists():
            # El puntero real puede "salir" del botón si otra ventana de prueba se abre encima: CTkButton
            # entonces descarta el clic
            target.event_generate("<Enter>")
            target.event_generate("<ButtonRelease-1>", x=4, y=4)
        self.pump()

    def press_key(self, widget, key="<Return>"):
        widget.focus_force()
        self.pump()
        widget.event_generate(key)
        self.pump()

    def reveal(self, widget):
        page = getattr(self.view, "page", None)
        if page is not None and str(widget).startswith(str(page) + "."):
            self.view._reveal(widget)
            self.pump()

    def assert_visible(self, widget):
        self.window.update_idletasks()
        assert widget.winfo_viewable(), f"{widget} no está a la vista"
        right = widget.winfo_rootx() + widget.winfo_width() - self.window.winfo_rootx()
        bottom = widget.winfo_rooty() + widget.winfo_height() - self.window.winfo_rooty()
        assert widget.winfo_width() > 4, f"{widget} sin ancho"
        assert right <= self.window.winfo_width() + 2, f"{widget} se sale a la derecha"
        assert bottom <= self.window.winfo_height() + 2, f"{widget} se sale abajo"

    def type(self, name, text):
        field = self.view.fields[name]
        self.reveal(field.entry)
        field.entry.delete(0, "end")
        field.entry.insert(0, text)
        self.pump()

    def select(self, name, caption):
        """Abre la lista de un campo, filtra y elige con Enter."""
        self.click(self.view.fields[name].button)
        self.wait(lambda: self.dialog is not None and self.dialog.filter.get() == "", "la lista")
        self.dialog.filter.set(caption)
        self.pump()
        self.dialog.accept()
        self.pump(0.2)

    def confirm(self):
        self.wait(lambda: self.dialog is not None, "la confirmación")
        self.click(self.dialog.confirm_button)

    def row_action(self, key, action, table="table"):
        buttons = getattr(self.view, table).row_actions[key]
        self.click(buttons[action])

    def log_in(self, email, password):
        self.type("email", email)
        self.type("password", password)
        self.click(self.view.button)

    def nav(self, key):
        self.click(self.window.shell.items[key])

    # Captura

    def shot(self, name):
        if not self.shots:
            return
        from PIL import ImageGrab
        self.shots.mkdir(parents=True, exist_ok=True)
        self.pump(0.35)
        handle = ctypes.windll.user32.GetAncestor(self.window.winfo_id(), 2)
        ImageGrab.grab(window=handle).save(self.shots / f"{name}.png")


def isolate(folder, server_url):
    """config.ini, preferencias y descargas en una carpeta aparte: no se toca el equipo de quien prueba."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    config = folder / "config.ini"
    config.write_text(f"[server]\nurl = {server_url}\n", encoding="utf-8")
    os.environ.update(H2OLAB_CONFIG=str(config), H2OLAB_DATA_DIR=str(folder),
                      H2OLAB_EXPORT_DIR=str(folder / "descargas"),
                      H2OLAB_NO_OPEN="1")
