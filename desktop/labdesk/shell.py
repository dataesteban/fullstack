"""Armazón con la sesión abierta: barra superior, menú lateral, contenido y estado del servidor."""

import customtkinter as ctk

from h2olab.core import modules, roles

from . import theme, widgets

SIDE_WIDTH = 212
NARROW_SIDE_WIDTH = 62
NARROW_WINDOW = 1040
_MAIN_LINKS = (("home", "Inicio", "view-dashboard-outline"), ("samples", "Muestras", "test-tube"),
               ("results", "Resultados", "clipboard-check-outline"))


def theme_icon():
    return "weather-sunny" if ctk.get_appearance_mode() == "Dark" else "weather-night"


class NavItem(ctk.CTkButton):
    def __init__(self, parent, label, icon, command):
        super().__init__(parent, text=f"  {label}", command=command, anchor="w", height=38, corner_radius=6,
                         fg_color="transparent", hover_color=theme.color("surface2"), border_width=0,
                         text_color=theme.color("text"), font=theme.font(14),
                         image=theme.icon_image(icon, "muted", 20))
        self.label = label
        self.icon = icon
        widgets.make_focusable(self, self.invoke)
        self._tooltip = None

    def set_active(self, active):
        self.configure(fg_color=theme.color("selected") if active else "transparent",
                       font=theme.font(14, "medium" if active else "regular"),
                       image=theme.icon_image(self.icon, "accent" if active else "muted", 20))

    def set_narrow(self, narrow):
        self.configure(text="" if narrow else f"  {self.label}", width=44 if narrow else 180,
                       anchor="center" if narrow else "w")


class Shell(ctk.CTkFrame):
    def __init__(self, window):
        super().__init__(window, fg_color=theme.color("bg"), corner_radius=0)
        self._window = window
        self._narrow = False
        self.items = {}
        self.columnconfigure(1, weight=1)
        self.rowconfigure(1, weight=1)
        self._build_topbar()
        self._build_sidebar()
        self.content = ctk.CTkFrame(self, fg_color=theme.color("bg"), corner_radius=0)
        self.content.grid(row=1, column=1, sticky="nsew")
        self._build_statusbar()
        self.bind("<Configure>", self._on_resize)

    def set_active(self, section):
        for key, item in self.items.items():
            item.set_active(key == section)

    def set_search(self, text):
        # Borrar un campo vacío quitaría también el texto de ayuda
        if self.search.get():
            self.search.delete(0, "end")
        if text:
            self.search.insert(0, text)

    def set_online(self, online):
        icon, tone = ("check-circle-outline", "none") if online else ("cloud-off-outline", "high")
        self.status.configure(text=" Servidor conectado" if online else " Sin conexión con el servidor",
                              image=theme.icon_image(icon, tone, 16), text_color=theme.color(tone))

    def show_identity(self):
        user = self._window.ctx.user
        name, role = self.identity
        name.configure(text=user["name"][:28])
        role.configure(text=roles.ROLE_NAMES[roles.get_role(user)])

    def refresh_theme_button(self):
        self.theme_button.configure(image=theme.icon_image(theme_icon(), "on_topbar"))

    def _build_topbar(self):
        bar = ctk.CTkFrame(self, height=56, fg_color=theme.color("topbar"), corner_radius=0)
        bar.grid(row=0, column=0, columnspan=2, sticky="ew")
        bar.columnconfigure(1, weight=1)
        bar.rowconfigure(0, minsize=56)
        self.brand = ctk.CTkLabel(bar, text=" h2o-lab", image=theme.icon_image("water", "on_topbar", 24),
                                  compound="left", font=theme.font(18, "bold"), text_color=theme.color("on_topbar"),
                                  width=196, anchor="w")
        self.brand.grid(row=0, column=0, padx=(16, 8))
        self.search = ctk.CTkEntry(bar, width=420, height=34, corner_radius=6, border_width=1,
                                   fg_color=theme.color("topfield"), border_color=theme.color("topfield"),
                                   text_color=theme.color("on_topbar"), font=theme.font(14),
                                   placeholder_text="Buscar en esta vista (Ctrl+K)",
                                   placeholder_text_color=theme.color("on_topbar_muted"))
        self.search.grid(row=0, column=1, sticky="w")
        self.search.bind("<KeyRelease>", lambda _e: self._window.apply_search(self.search.get()), add="+")
        right = ctk.CTkFrame(bar, fg_color="transparent")
        right.grid(row=0, column=2, padx=8)
        identity = ctk.CTkFrame(right, fg_color="transparent")
        self.identity = [ctk.CTkLabel(identity, text="", font=theme.font(size), text_color=theme.color(tone),
                                      height=17, anchor="e")
                         for size, tone in ((14, "on_topbar"), (12, "on_topbar_muted"))]
        for label in self.identity:
            label.pack(anchor="e")
        identity.pack(side="left", padx=8)
        self.show_identity()
        self.theme_button = widgets.IconButton(right, theme_icon(), "Cambiar tema", self._window.toggle_theme,
                                               kind="topbar")
        self.reload_button = widgets.IconButton(right, "refresh", "Recargar (F5)", self._window.reload, kind="topbar")
        self.logout_button = widgets.IconButton(right, "logout", "Cerrar sesión", self._window.ctx.log_out,
                                                kind="topbar")
        for button in (self.theme_button, self.reload_button, self.logout_button):
            button.pack(side="left", padx=2)

    def _build_sidebar(self):
        self.side = ctk.CTkFrame(self, width=SIDE_WIDTH, fg_color=theme.color("side"), corner_radius=0)
        self.side.grid(row=1, column=0, sticky="ns")
        self.side.pack_propagate(False)
        self.build_navigation()

    def build_navigation(self):
        """Menú según el rol vigente."""
        for child in self.side.winfo_children():
            child.destroy()
        self.items = {}
        ctk.CTkFrame(self.side, height=8, fg_color="transparent").pack()
        for route, label, icon in _MAIN_LINKS:
            self._add_item(route, label, icon, route, {})
        if roles.is_admin(self._window.ctx.user):
            ctk.CTkFrame(self.side, height=1, fg_color=theme.color("border")).pack(fill="x", padx=12, pady=8)
            for module in modules.MODULES.values():
                label = "Encargados" if module is modules.SUPERVISORS else module.title
                self._add_item(module.path, label, module.icon, "records", {"module": module.path})

    def _add_item(self, key, label, icon, route, params):
        item = NavItem(self.side, label, icon, lambda: self._window.navigate(route, **params))
        item.pack(fill="x", padx=8, pady=1)
        if self._narrow:
            item.set_narrow(True)
        widgets.Tooltip(item, label)
        self.items[key] = item

    def _build_statusbar(self):
        bar = ctk.CTkFrame(self, height=32, fg_color=theme.color("side"), corner_radius=0)
        bar.grid(row=2, column=0, columnspan=2, sticky="ew")
        self.status = ctk.CTkLabel(bar, text="", compound="left", font=theme.font(12), height=30)
        self.status.pack(side="left", padx=12)
        ctk.CTkLabel(bar, text=self._window.ctx.settings.server_url, font=theme.font(12), height=30,
                     text_color=theme.color("muted")).pack(side="left", padx=12)
        self.set_online(True)

    def _on_resize(self, event):
        width = event.width / theme.get_scale(self)
        narrow = width < NARROW_WINDOW
        if narrow == self._narrow:
            return
        self._narrow = narrow
        self.side.configure(width=NARROW_SIDE_WIDTH if narrow else SIDE_WIDTH)
        for item in self.items.values():
            item.set_narrow(narrow)
        self.brand.configure(width=40 if narrow else 196, text="" if narrow else " h2o-lab")
        self.search.configure(width=240 if narrow else 420)
