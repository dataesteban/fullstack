"""Avisos y ventanas de la propia app: el único módulo que las dibuja."""

import functools
import tkinter

import customtkinter as ctk

from h2olab.core import notices
from h2olab.core.formats import fold_text

from . import theme, widgets

SUCCESS_MS = 3500
_STYLES = {
    notices.SUCCESS: ("check-circle-outline", "none"),
    notices.VALIDATION: ("alert-outline", "medium"),
    notices.RULE: ("cancel", "high"),
    notices.SESSION: ("lock-clock", "medium"),
    notices.SERVER: ("alert-octagon-outline", "high"),
    notices.OFFLINE: ("cloud-off-outline", "pending"),
}


class Notifier:
    """Un aviso a la vez, en una franja propia sobre el contenido: nunca tapa un control.
    El de éxito se cierra solo; los errores, al cerrarlos o al cambiar de pantalla."""

    def __init__(self, window):
        self._window = window
        self._banner = None
        self._expiry = None
        self.current = None

    def show(self, notice):
        self.clear()
        icon, tone = _STYLES[notice.kind]
        shell, view = self._window.shell, self._window.view
        banner = ctk.CTkFrame(shell.content if shell else self._window, fg_color=theme.color(f"{tone}_bg"),
                              corner_radius=0)
        ctk.CTkLabel(banner, text="", image=theme.icon_image(icon, tone, 22)).pack(side="left", padx=(16, 8), pady=8)
        widgets.IconButton(banner, "close", "Cerrar el aviso", self.clear, size=28).pack(side="right", padx=8)
        widgets.Text(banner, notice.message, 14, tone, "medium").pack(side="left", fill="x", expand=True, pady=8)
        before = {"before": view} if view is not None and view.winfo_manager() == "pack" else {}
        banner.pack(side="top", fill="x", **before)
        self._banner, self.current = banner, notice
        if notice.kind == notices.SUCCESS:
            self._expiry = self._window.after(SUCCESS_MS, self.clear)

    def clear_failure(self):
        """Los errores no siguen a la persona a otra pantalla; la confirmación de guardado sí."""
        if self.current is not None and self.current.kind != notices.SUCCESS:
            self.clear()

    def clear(self):
        if self._expiry:
            self._window.after_cancel(self._expiry)
            self._expiry = None
        if self._banner:
            self._banner.destroy()
        self._banner = self.current = None


class Dialog(widgets.Panel):
    """Panel centrado que retiene el teclado y el ratón hasta que se responde. Escape lo cierra."""

    def __init__(self, window, title, width=420):
        super().__init__(window)
        self._window = window
        self._previous = window.focus_get()
        window.dialog = self
        self.configure(border_color=theme.color("accent"), border_width=2)
        widgets.Text(self, title, 18, weight="medium", wrap=False).pack(fill="x", padx=20, pady=(16, 4))
        ctk.CTkFrame(self, width=width, height=1, fg_color=theme.color("border")).pack(padx=20)
        self.place(relx=0.5, rely=0.45, anchor="center")
        self.lift()
        self.after_idle(self._hold_input)

    def _hold_input(self):
        if self.winfo_exists():
            self.grab_set()

    def trap_keyboard(self, *controls):
        """Tab y Mayús+Tab circulan entre los controles del diálogo y Escape lo cierra."""
        for index, control in enumerate(controls):
            # CTkEntry.bind llega a su campo de texto; en los demás el foco está en el propio widget
            bind = control.bind if isinstance(control, ctk.CTkEntry) else functools.partial(tkinter.Misc.bind, control)
            bind("<Escape>", lambda _e: self.close(), add="+")
            for sequence, step in (("<Tab>", 1), ("<Shift-Tab>", -1)):
                target = controls[(index + step) % len(controls)]
                bind(sequence, lambda _e, target=target: _move_focus(target), add="+")

    def close(self):
        if not self.winfo_exists():
            return
        self._window.dialog = None
        self.grab_release()
        self.destroy()
        if self._previous is not None and self._previous.winfo_exists():
            self._previous.focus_set()


def _move_focus(widget):
    widget.focus_set()
    return "break"


class ConfirmDialog(Dialog):
    def __init__(self, window, title, message, action, on_confirm, danger=False):
        super().__init__(window, title)
        widgets.Text(self, message, 14).pack(fill="x", padx=20, pady=12)
        row = ctk.CTkFrame(self, fg_color="transparent")
        row.pack(fill="x", padx=20, pady=(0, 16))

        def confirm():
            self.close()
            on_confirm()

        self.confirm_button = widgets.Button(row, action, confirm, "danger" if danger else "primary")
        self.confirm_button.pack(side="right")
        self.cancel_button = widgets.Button(row, "Cancelar", self.close)
        self.cancel_button.pack(side="right", padx=8)
        self.trap_keyboard(self.cancel_button, self.confirm_button)
        # Lo seguro tiene el foco: un Enter de más no borra nada
        self.after_idle(self.cancel_button.focus_set)


class ListDialog(Dialog):
    """Elegir una opción escribiendo parte del nombre o con las flechas."""

    def __init__(self, window, title, options, value, on_pick):
        super().__init__(window, title, width=320)
        self._choices = list(options)
        self._shown = self._choices
        self._on_pick = on_pick
        self.filter = widgets.Field(self, "Buscar", on_change=lambda _text: self._fill(value))
        self.filter.pack(fill="x", padx=20, pady=(8, 4))
        box = ctk.CTkFrame(self, fg_color="transparent")
        box.pack(fill="both", padx=20)
        self.listbox = tkinter.Listbox(
            box, height=min(9, len(self._choices)), activestyle="none", exportselection=False, borderwidth=0,
            highlightthickness=1, highlightbackground=theme.current("field_border"),
            highlightcolor=theme.current("accent"), bg=theme.current("surface"), fg=theme.current("text"),
            selectbackground=theme.current("selected"), selectforeground=theme.current("text"),
            font=theme.tk_font(window, 14))
        bar = ctk.CTkScrollbar(box, command=self.listbox.yview)
        self.listbox.configure(yscrollcommand=bar.set)
        self.listbox.pack(side="left", fill="both", expand=True)
        bar.pack(side="left", fill="y")
        cancel = widgets.Button(self, "Cancelar", self.close)
        cancel.pack(anchor="e", padx=20, pady=12)
        self.trap_keyboard(self.filter.entry, self.listbox, cancel)
        self.listbox.bind("<ButtonRelease-1>", lambda _e: self.accept())
        self.listbox.bind("<Return>", lambda _e: self.accept())
        self.filter.entry.bind("<Return>", lambda _e: self.accept(), add="+")
        self.filter.entry.bind("<Down>", lambda _e: self.listbox.focus_set(), add="+")
        self._fill(value)
        self.after_idle(self.filter.focus)

    def _fill(self, value):
        needle = fold_text(self.filter.get().strip())
        self._shown = [option for option in self._choices if needle in fold_text(option[1])]
        self.listbox.delete(0, "end")
        for _key, text in self._shown:
            self.listbox.insert("end", f" {text}")
        if self._shown:
            index = next((i for i, (key, _t) in enumerate(self._shown) if str(key) == str(value)), 0)
            self.listbox.selection_set(index)
            self.listbox.activate(index)
            self.listbox.see(index)

    def accept(self):
        if not self._shown:
            return
        selected = self.listbox.curselection()
        index = self.listbox.index("active") if self.listbox.focus_get() is self.listbox else (
            selected[0] if selected else 0)
        key = self._shown[index][0]
        self.close()
        self._on_pick(key)
