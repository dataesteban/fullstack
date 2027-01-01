"""La única ventana: cambia de pantalla, avisa, confirma y vigila el servidor."""

import logging
import queue

import customtkinter as ctk

from h2olab.core import notices, roles

from . import theme
from .feedback import ConfirmDialog, ListDialog, Notifier
from .shell import Shell

POLL_MS = 30
SERVER_CHECK_MS = 30000
FOCUS_CHECK_MS = 300
SIZE = (1280, 760)
MIN_SIZE = (760, 480)
ROLE_CHANGED = "Su rol cambió. Se actualizó el menú."
ROLE_CHANGED_KEEPING_FORM = "Su rol cambió. Lo que escribió sigue en pantalla."

logger = logging.getLogger("h2olab")


def _is_allowed(route, params, user):
    """Los módulos y el registro de una muestra nueva son solo de administradores."""
    admin_only = route in ("records", "record_form") or (route == "sample_form" and not params.get("sample_id"))
    return not admin_only or roles.is_admin(user)


class MainThreadQueue:
    """tkinter no admite llamadas desde otros hilos: las respuestas esperan aquí."""

    def __init__(self):
        self._jobs = queue.Queue()

    def post(self, job):
        self._jobs.put(job)

    def drain(self):
        while True:
            try:
                job = self._jobs.get_nowait()
            except queue.Empty:
                return
            job()


class Window(ctk.CTk):
    def __init__(self, ctx, jobs, routes):
        ctk.set_appearance_mode(ctx.settings.theme)
        super().__init__(fg_color=theme.color("bg"))
        self.ctx = ctx
        ctx.window = self
        self._jobs = jobs
        self._routes = routes
        self.shell = None
        self.view = None
        self.dialog = None
        self.notifier = Notifier(self)
        self.title("H2O-LAB")
        self._fit_screen()
        self.bind_all("<Control-k>", lambda _e: self._focus_search())
        self.bind_all("<F5>", lambda _e: self.reload())
        self.protocol("WM_DELETE_WINDOW", self.request_close)
        self.after(POLL_MS, self._poll)
        self.after(SERVER_CHECK_MS, self._watch_server)
        self._was_away = False
        self.after(FOCUS_CHECK_MS, self._watch_focus)
        self.show_login()

    # Pantallas

    def show_login(self):
        self._show_outside("login")

    def show_settings(self):
        self._show_outside("settings")

    def open_session(self):
        self._clear()
        self.shell = Shell(self)
        self.shell.pack(fill="both", expand=True)
        self.navigate("home")

    def navigate(self, route, /, **params):
        """Cambia de pantalla; si hay cambios sin guardar, pregunta antes."""
        if self.view is not None and self.shell is not None:
            self.view.can_leave(lambda: self._replace(route, params))
        else:
            self._replace(route, params)

    def reload(self):
        """Con un diálogo abierto no hace nada: primero hay que responderlo."""
        if self.shell is None or self.view is None or self.dialog is not None:
            return
        self.ctx.refresh_profile_if_stale()
        self.navigate(self.view.route, **self.view.params)

    def request_close(self):
        self.dismiss_dialog()
        if self.view is None or not self.view.dirty:
            self.destroy()
            return
        # Minimizada no se vería la pregunta
        if self.state() == "iconic":
            self.deiconify()
        self.confirm("¿Cerrar sin guardar?", "Se perderá lo que escribió.", "Cerrar", self.destroy)

    def dismiss_dialog(self):
        if self.dialog is not None:
            self.dialog.close()

    def apply_role_change(self):
        """Redibuja según el rol nuevo. Un formulario con cambios se queda como está."""
        if self.view is not None and self.view.dirty:
            self.shell.build_navigation()
            self.shell.show_identity()
            self.shell.set_active(self.view.section)
            self.notify(notices.Notice(notices.RULE, ROLE_CHANGED_KEEPING_FORM))
            return
        self.open_session()
        self.succeed(ROLE_CHANGED)

    def _show_outside(self, route):
        self._clear()
        self._replace(route, {})

    def _clear(self):
        self.dismiss_dialog()
        self.notifier.clear()
        for widget in (self.view, self.shell):
            if widget is not None:
                widget.destroy()
        self.view = self.shell = None
        self.title("H2O-LAB")

    def _replace(self, route, params):
        # El rol pudo bajar con un formulario abierto: de él no se sale a lo que ya no le corresponde
        if self.shell is not None and not _is_allowed(route, params, self.ctx.user):
            route, params = "home", {}
        self.dismiss_dialog()
        if self.view is not None:
            self.notifier.clear_failure()
            self.view.destroy()
        view_class = self._routes[route]
        host = self.shell.content if self.shell is not None else self
        self.view = view_class(host, self, route, params)
        self.view.pack(fill="both", expand=True)
        if self.shell is not None:
            self.shell.set_active(self.view.section)
            self.shell.set_search(params.get("search", ""))
            self.title(f"H2O-LAB | {self.view.title}")
        # El foco sale del campo destruido y vuelve a la pantalla nueva
        self.view.focus_set()
        self.view.start()

    # Búsqueda, tema y estado

    def apply_search(self, text):
        if self.view is not None:
            self.view.apply_search(text)

    def _focus_search(self):
        if self.shell is not None and self.dialog is None:
            self.shell.search.focus_set()

    def toggle_theme(self):
        name = "light" if ctk.get_appearance_mode() == "Dark" else "dark"
        self.ctx.settings.save_theme(name)
        ctk.set_appearance_mode(name)
        if self.shell is not None:
            self.shell.refresh_theme_button()
        elif self.view is not None:
            self.view.refresh_theme_button()

    def set_online(self, online):
        if self.shell is not None:
            self.shell.set_online(online)

    def _watch_server(self):
        if self.shell is not None:
            url = self.ctx.settings.server_url
            self.ctx.tasks.run(lambda: self.ctx.api.check_server(url),
                               lambda _result, error: self.set_online(error is None), key="server-check")
        self.after(SERVER_CHECK_MS, self._watch_server)

    # Avisos y preguntas

    def notify(self, notice):
        self.notifier.show(notice)

    def succeed(self, message):
        self.notify(notices.Notice(notices.SUCCESS, message))

    def confirm(self, title, message, action, on_confirm, danger=False):
        """Un solo diálogo a la vez: si ya hay uno, sigue ese."""
        return self.dialog or ConfirmDialog(self, title, message, action, on_confirm, danger)

    def choose(self, title, options, value, on_pick):
        return self.dialog or ListDialog(self, title, options, value, on_pick)

    def report_callback_exception(self, exception_type, error, trace):
        """Nada de trazas en pantalla: el detalle queda en el registro."""
        logger.error("Fallo no previsto", exc_info=(exception_type, error, trace))
        self.notify(notices.Notice(notices.SERVER, notices.SERVER_PROBLEM))

    def has_focus(self):
        """False cuando la persona está en otro programa."""
        return bool(str(self.tk.call("focus", "-displayof", ".")))

    def _watch_focus(self):
        # Tk no avisa en Windows que se volvió a la ventana (<Activate> no llega): se consulta
        away = not self.has_focus()
        if self._was_away and not away and self.shell is not None:
            self.ctx.refresh_profile_if_stale()
        self._was_away = away
        self.after(FOCUS_CHECK_MS, self._watch_focus)

    def _poll(self):
        try:
            self._jobs.drain()
        finally:
            self.after(POLL_MS, self._poll)

    def _fit_screen(self):
        scale = ctk.ScalingTracker.get_window_scaling(self)
        screen_width, screen_height = self.winfo_screenwidth() / scale, self.winfo_screenheight() / scale
        width = int(min(SIZE[0], screen_width - 16))
        height = int(min(SIZE[1], screen_height - 80))
        self.minsize(min(MIN_SIZE[0], width), min(MIN_SIZE[1], height))
        self.geometry(f"{width}x{height}+{max(0, int((screen_width - width) * scale / 2))}+8")
