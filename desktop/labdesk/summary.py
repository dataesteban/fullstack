"""Lectura del IRCA con su nivel, veredicto y regla. La usan el formulario y el detalle del resultado."""

import customtkinter as ctk

from h2olab.core.formats import format_number
from h2olab.core.results import describe_level, describe_verdict

from . import theme, widgets
from .charts import Ruler


class IrcaSummary(widgets.Panel):
    def __init__(self, parent):
        super().__init__(parent)
        self._result = None
        self._compact = False
        self._reading = ctk.CTkFrame(self, fg_color="transparent")
        self.value = ctk.CTkLabel(self._reading, text="", font=theme.font(56, "light"), text_color=theme.color("text"))
        self.value.pack(side="left")
        ctk.CTkLabel(self._reading, text=" % IRCA", font=theme.font(14), text_color=theme.color("muted")
                     ).pack(side="left", anchor="s", pady=(0, 10))
        self._verdict_box = ctk.CTkFrame(self, fg_color="transparent")
        self.ruler = Ruler(self, None)
        self.message = widgets.Text(self, "", 13, "muted")
        self.alerts = widgets.Text(self, "", 12, "medium")
        self.level_label = ""
        self.verdict = ""

    def set_compact(self, compact):
        self._compact = compact
        self.value.configure(font=theme.font(36 if compact else 56, "light"))
        self._arrange()

    def show(self, result, message=""):
        """result es None, o lo que devuelve el servidor con irca, nivel_riesgo, resultado y alertas."""
        self._result = result if result and result.get("irca") is not None else None
        for child in self._verdict_box.winfo_children():
            child.destroy()
        self.level_label = self.verdict = ""
        if self._result:
            level = describe_level(self._result)
            self.level_label, self.verdict = level.label, describe_verdict(self._result)
            self.value.configure(text=format_number(self._result["irca"]))
            widgets.Chip(self._verdict_box, level.label, level.icon, level.key).pack(anchor="w")
            widgets.Text(self._verdict_box, self.verdict, 18, weight="bold", wrap=False).pack(anchor="w")
            self.ruler.set_irca(self._result["irca"])
        self.message.configure(text=message or ("" if self._result else "Aún no hay IRCA para estos valores."))
        self.alerts.configure(text="\n".join((result or {}).get("alertas", [])))
        self._arrange()

    def _arrange(self):
        parts = (self._reading, self._verdict_box, self.ruler, self.message, self.alerts)
        for part in parts:
            part.pack_forget()
            part.grid_forget()
        visible = [part for part in (self._reading, self._verdict_box) if self._result]
        if self._result and not self._compact:
            visible.append(self.ruler)
        visible += [label for label in (self.message, self.alerts) if label.cget("text")]
        for part in visible:
            if self._compact and part in (self._reading, self._verdict_box):
                part.pack(side="left", padx=(14, 0), pady=8)
            else:
                part.pack(fill="x", padx=16, pady=4)
