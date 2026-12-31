# -*- coding: utf-8 -*-
"""H2O-LAB Mobile – KivyMD 1.1.1"""

__version__ = "1.0"

from kivy.lang import Builder
from kivy.clock import Clock
from kivy.uix.screenmanager import Screen, SlideTransition

from kivymd.app import MDApp
from kivymd.uix.snackbar import Snackbar
from kivymd.uix.dialog import MDDialog
from kivymd.uix.button import MDFlatButton, MDRaisedButton
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.textfield import MDTextField
from kivymd.uix.scrollview import MDScrollView
from kivymd.uix.list import TwoLineListItem

import threading
from datetime import date
import db

# ══════════════════════════════════════════════════════════════════════════════
KV = """
ScreenManager:
    LoginScreen:
    HomeScreen:
    MuestrasScreen:
    ResultadosScreen:

# ─── LOGIN ────────────────────────────────────────────────────────────────────
<LoginScreen>:
    name: 'login'
    MDBoxLayout:
        orientation: 'vertical'
        md_bg_color: 0.07, 0.09, 0.17, 1
        padding: "36dp"
        spacing: "10dp"

        Widget:
            size_hint_y: 0.08

        MDLabel:
            text: "H2O-LAB"
            font_style: "H3"
            bold: True
            halign: "center"
            theme_text_color: "Custom"
            text_color: 0.3, 0.75, 1, 1
            size_hint_y: None
            height: self.texture_size[1]

        MDLabel:
            text: "Sistema de Gestión de Muestras"
            font_style: "Subtitle1"
            halign: "center"
            theme_text_color: "Secondary"
            size_hint_y: None
            height: self.texture_size[1]

        Widget:
            size_hint_y: 0.08

        MDCard:
            orientation: "vertical"
            padding: "20dp"
            spacing: "10dp"
            md_bg_color: 0.11, 0.14, 0.24, 1
            radius: [14]
            elevation: 6
            size_hint_y: None
            height: "280dp"

            MDTextField:
                id: fld_email
                hint_text: "Correo electrónico"
                mode: "rectangle"
                icon_right: "email-outline"
                on_text_validate: fld_pass.focus = True

            MDTextField:
                id: fld_pass
                hint_text: "Contraseña"
                password: True
                mode: "rectangle"
                icon_right: "lock-outline"
                on_text_validate: root.do_login()

            MDTextField:
                id: fld_host
                hint_text: "IP servidor (ej: 192.168.1.X)"
                text: "127.0.0.1"
                mode: "rectangle"
                font_size: "12sp"
                icon_right: "server-network"

            MDRaisedButton:
                text: "INGRESAR"
                size_hint_x: 1
                height: "48dp"
                size_hint_y: None
                md_bg_color: 0.18, 0.47, 0.75, 1
                on_release: root.do_login()

            MDLabel:
                id: lbl_error
                text: ""
                theme_text_color: "Custom"
                text_color: 1, 0.35, 0.35, 1
                halign: "center"
                size_hint_y: None
                height: self.texture_size[1]

        Widget:

# ─── HOME ─────────────────────────────────────────────────────────────────────
<HomeScreen>:
    name: 'home'
    MDBoxLayout:
        orientation: 'vertical'
        md_bg_color: 0.07, 0.09, 0.17, 1

        MDTopAppBar:
            title: "H2O-LAB"
            md_bg_color: 0.09, 0.12, 0.21, 1
            right_action_items: [["logout-variant", lambda x: root.logout()]]
            elevation: 2

        ScrollView:
            MDBoxLayout:
                orientation: 'vertical'
                padding: "16dp"
                spacing: "14dp"
                adaptive_height: True

                MDLabel:
                    id: lbl_welcome
                    text: "Bienvenido"
                    font_style: "H6"
                    bold: True
                    theme_text_color: "Primary"
                    size_hint_y: None
                    height: self.texture_size[1]

                MDLabel:
                    id: lbl_rol
                    text: ""
                    font_style: "Caption"
                    theme_text_color: "Secondary"
                    size_hint_y: None
                    height: self.texture_size[1]

                MDBoxLayout:
                    orientation: 'horizontal'
                    spacing: "12dp"
                    size_hint_y: None
                    height: "88dp"

                    MDCard:
                        md_bg_color: 0.09, 0.22, 0.4, 1
                        padding: "10dp"
                        radius: [12]
                        MDBoxLayout:
                            orientation: 'vertical'
                            MDLabel:
                                id: stat_muestras
                                text: "—"
                                font_style: "H4"
                                bold: True
                                halign: "center"
                                theme_text_color: "Custom"
                                text_color: 0.3, 0.75, 1, 1
                            MDLabel:
                                text: "Muestras"
                                halign: "center"
                                font_style: "Caption"

                    MDCard:
                        md_bg_color: 0.09, 0.28, 0.18, 1
                        padding: "10dp"
                        radius: [12]
                        MDBoxLayout:
                            orientation: 'vertical'
                            MDLabel:
                                id: stat_resultados
                                text: "—"
                                font_style: "H4"
                                bold: True
                                halign: "center"
                                theme_text_color: "Custom"
                                text_color: 0.25, 0.85, 0.5, 1
                            MDLabel:
                                text: "Resultados"
                                halign: "center"
                                font_style: "Caption"

                    MDCard:
                        md_bg_color: 0.25, 0.18, 0.09, 1
                        padding: "10dp"
                        radius: [12]
                        MDBoxLayout:
                            orientation: 'vertical'
                            MDLabel:
                                id: stat_clientes
                                text: "—"
                                font_style: "H4"
                                bold: True
                                halign: "center"
                                theme_text_color: "Custom"
                                text_color: 1, 0.75, 0.3, 1
                            MDLabel:
                                text: "Clientes"
                                halign: "center"
                                font_style: "Caption"

                MDRaisedButton:
                    text: "🧪   Muestras"
                    size_hint_x: 1
                    size_hint_y: None
                    height: "54dp"
                    md_bg_color: 0.09, 0.22, 0.45, 1
                    on_release: root.go_to("muestras")

                MDRaisedButton:
                    text: "📊   Resultados"
                    size_hint_x: 1
                    size_hint_y: None
                    height: "54dp"
                    md_bg_color: 0.09, 0.3, 0.2, 1
                    on_release: root.go_to("resultados")

# ─── MUESTRAS ─────────────────────────────────────────────────────────────────
<MuestrasScreen>:
    name: 'muestras'
    MDBoxLayout:
        orientation: 'vertical'
        md_bg_color: 0.07, 0.09, 0.17, 1

        MDTopAppBar:
            id: toolbar_m
            title: "Muestras"
            left_action_items: [["arrow-left", lambda x: root.go_back()]]
            md_bg_color: 0.09, 0.12, 0.21, 1
            elevation: 2

        MDTextField:
            id: search_m
            hint_text: "Buscar por documento, tipo, departamento..."
            mode: "rectangle"
            size_hint_y: None
            height: "46dp"
            on_text: root.filter_list(self.text)

        MDScrollView:
            MDList:
                id: list_muestras

# ─── RESULTADOS ───────────────────────────────────────────────────────────────
<ResultadosScreen>:
    name: 'resultados'
    MDBoxLayout:
        orientation: 'vertical'
        md_bg_color: 0.07, 0.09, 0.17, 1

        MDTopAppBar:
            id: toolbar_r
            title: "Resultados"
            left_action_items: [["arrow-left", lambda x: root.go_back()]]
            md_bg_color: 0.09, 0.12, 0.21, 1
            elevation: 2

        MDTextField:
            id: search_r
            hint_text: "Buscar por documento o ID muestra..."
            mode: "rectangle"
            size_hint_y: None
            height: "46dp"
            on_text: root.filter_list(self.text)

        MDScrollView:
            MDList:
                id: list_resultados
"""


# ══════════════════════════════════════════════════════════════════════════════
#  SCREENS
# ══════════════════════════════════════════════════════════════════════════════

ROLES = {0: "Administrador", 1: "Admin. Secundario", 2: "Administrativo"}


class LoginScreen(Screen):
    def do_login(self):
        email  = self.ids.fld_email.text.strip()
        passwd = self.ids.fld_pass.text
        if not email or not passwd:
            self.ids.lbl_error.text = "Completa todos los campos"
            return
        db.HOST = self.ids.fld_host.text.strip() or "127.0.0.1"
        self.ids.lbl_error.text = "Conectando..."

        def _run():
            try:
                user, err = db.login(email, passwd)
            except Exception as e:
                user, err = None, f"Error de conexión: {e}"
            Clock.schedule_once(lambda dt: self._after(user, err))

        threading.Thread(target=_run, daemon=True).start()

    def _after(self, user, err):
        if err:
            self.ids.lbl_error.text = err
            return
        app = MDApp.get_running_app()
        app.user = user
        home = self.manager.get_screen("home")
        home.setup()
        self._go("home", "left")

    def _go(self, name, direction):
        self.manager.transition = SlideTransition(direction=direction)
        self.manager.current = name


class HomeScreen(Screen):
    def setup(self):
        app = MDApp.get_running_app()
        u = app.user
        self.ids.lbl_welcome.text = f"Hola, {u['name']}"
        self.ids.lbl_rol.text = ROLES.get(u["Tipo_usuario"], "")
        threading.Thread(target=self._load_stats, daemon=True).start()

    def _load_stats(self):
        try:
            s = db.get_stats()
            Clock.schedule_once(lambda dt: self._show_stats(s))
        except Exception:
            pass

    def _show_stats(self, s):
        self.ids.stat_muestras.text   = str(s["muestras"])
        self.ids.stat_resultados.text = str(s["resultados"])
        self.ids.stat_clientes.text   = str(s["clientes"])

    def go_to(self, name):
        scr = self.manager.get_screen(name)
        scr.load_data()
        self.manager.transition = SlideTransition(direction="left")
        self.manager.current = name

    def logout(self):
        MDApp.get_running_app().user = None
        self.manager.transition = SlideTransition(direction="right")
        self.manager.current = "login"


class MuestrasScreen(Screen):
    _rows = []

    def load_data(self):
        app = MDApp.get_running_app()
        tipo = app.user["Tipo_usuario"]
        # Ajustar toolbar: "+" solo para admin y admin secundario
        actions = [["plus-circle-outline", lambda x: self.new_muestra()]] if tipo in (0, 1) else []
        self.ids.toolbar_m.right_action_items = actions
        self.ids.list_muestras.clear_widgets()
        threading.Thread(target=self._fetch, daemon=True).start()

    def _fetch(self):
        try:
            rows = db.get_muestras()
            Clock.schedule_once(lambda dt: self._populate(rows))
        except Exception as e:
            msg = str(e)
            Clock.schedule_once(lambda dt: Snackbar(text=msg).open())

    def _populate(self, rows):
        self._rows = rows
        self._render(rows)

    def _render(self, rows):
        lst = self.ids.list_muestras
        lst.clear_widgets()
        if not rows:
            lst.add_widget(TwoLineListItem(
                text="Sin registros",
                secondary_text="No hay muestras disponibles"
            ))
            return
        for r in rows:
            nombre = r.get("NombreCompleto") or r.get("documento", "?")
            lugar  = f"{r.get('DepNombre','?')} · {r.get('CiuNombre','?')}"
            item = TwoLineListItem(
                text=f"#{r['id_muestra']}  {nombre}",
                secondary_text=f"{r['tipo_muestra']} · {lugar}",
            )
            item.bind(on_release=lambda x, row=dict(r): self.show_menu(row))
            lst.add_widget(item)

    def filter_list(self, q):
        q = q.lower()
        filtered = [r for r in self._rows
                    if q in str(r.get("documento", "")).lower()
                    or q in str(r.get("NombreCompleto", "")).lower()
                    or q in str(r.get("tipo_muestra", "")).lower()
                    or q in str(r.get("DepNombre", "")).lower()]
        self._render(filtered)

    def show_menu(self, row):
        app  = MDApp.get_running_app()
        tipo = app.user["Tipo_usuario"]
        nombre = row.get("NombreCompleto") or row.get("documento", "?")

        buttons = [
            MDFlatButton(text="📋 Ver detalle",
                         on_release=lambda x: (dialog.dismiss(), self._detail(row))),
            MDFlatButton(text="✏ Editar",
                         on_release=lambda x: (dialog.dismiss(), self._form(row))),
            MDRaisedButton(
                text="📊 Registrar resultado",
                md_bg_color=(0.09, 0.3, 0.2, 1),
                on_release=lambda x: (dialog.dismiss(), self._reg_resultado(row))
            ),
        ]
        if tipo in (0, 1):
            buttons.append(MDRaisedButton(
                text="🗑 Eliminar",
                md_bg_color=(0.6, 0.1, 0.1, 1),
                on_release=lambda x: (dialog.dismiss(), self._confirm_delete(row))
            ))

        dialog = MDDialog(
            title=f"Muestra #{row['id_muestra']}",
            text=f"Cliente: {nombre}\nTipo: {row['tipo_muestra']}",
            buttons=buttons
        )
        dialog.open()

    def _detail(self, row):
        skip = {"created_at", "updated_at"}
        lines = [f"{k}: {v}" for k, v in row.items() if v is not None and k not in skip]
        d = MDDialog(
            title=f"Detalle – Muestra #{row['id_muestra']}",
            text="\n".join(lines),
            buttons=[MDFlatButton(text="Cerrar", on_release=lambda x: d.dismiss())]
        )
        d.open()

    def new_muestra(self):
        self._form(None)

    def _form(self, row):
        content = MDBoxLayout(
            orientation="vertical", spacing="6dp",
            padding=("4dp", 0), adaptive_height=True
        )
        fields = {}
        defs = [
            ("documento",        "Documento *",                       ""),
            ("NombreCompleto",   "Nombre cliente",                    ""),
            ("punto_muestreo",   "Punto de muestreo",                 ""),
            ("tipo_muestra",     "Tipo (Simple/Compuesta/Integrada)", "Simple"),
            ("fecha_rrecepcion", "Fecha recepción (AAAA-MM-DD)",      str(date.today())),
            ("hora_rrecepcion",  "Hora recepción (HH:MM)",            ""),
            ("fecha_muestreo",   "Fecha muestreo (AAAA-MM-DD)",       str(date.today())),
            ("hora_muestreo",    "Hora muestreo (HH:MM)",             ""),
            ("id_departamento",  "ID Departamento",                   ""),
            ("id_municipio",     "ID Municipio",                      ""),
            ("direccion",        "Dirección",                         ""),
            ("latitud",          "Latitud",                           ""),
            ("longitud",         "Longitud",                          ""),
            ("altitud",          "Altitud",                           ""),
        ]
        for key, hint, default in defs:
            fld = MDTextField(hint_text=hint, mode="rectangle",
                              size_hint_y=None, height="48dp")
            fld.text = str(row.get(key) or "") if row else default
            fields[key] = fld
            content.add_widget(fld)

        scroll = MDScrollView(size_hint_y=None, height="400dp")
        scroll.add_widget(content)

        def save(x):
            d = {k: w.text for k, w in fields.items()}
            optional = {"NombreCompleto"}
            missing = [k for k, v in d.items() if k not in optional and not v.strip()]
            if missing:
                Snackbar(text=f"Faltan: {', '.join(missing)}").open()
                return
            try:
                if row:
                    db.update_muestra(row["id_muestra"], d)
                    Snackbar(text="Muestra actualizada ✓").open()
                else:
                    db.create_muestra(d)
                    Snackbar(text="Muestra registrada ✓").open()
                dialog.dismiss()
                self.load_data()
            except Exception as e:
                Snackbar(text=str(e)).open()

        dialog = MDDialog(
            title="Editar Muestra" if row else "Nueva Muestra",
            type="custom",
            content_cls=scroll,
            buttons=[
                MDFlatButton(text="Cancelar", on_release=lambda x: dialog.dismiss()),
                MDRaisedButton(text="Guardar", on_release=save)
            ]
        )
        dialog.open()

    def _reg_resultado(self, muestra_row):
        res_scr = self.manager.get_screen("resultados")
        res_scr.load_data(open_form_for=muestra_row)
        self.manager.transition = SlideTransition(direction="left")
        self.manager.current = "resultados"

    def _confirm_delete(self, row):
        def do_del(x):
            try:
                db.delete_muestra(row["id_muestra"])
                Snackbar(text="Muestra eliminada").open()
                self.load_data()
                dlg.dismiss()
            except Exception as e:
                Snackbar(text=str(e)).open()

        dlg = MDDialog(
            title="¿Eliminar muestra?",
            text=f"Se eliminará la muestra #{row['id_muestra']}. No se puede deshacer.",
            buttons=[
                MDFlatButton(text="Cancelar", on_release=lambda x: dlg.dismiss()),
                MDRaisedButton(text="Eliminar", md_bg_color=(0.7, 0.1, 0.1, 1),
                               on_release=do_del)
            ]
        )
        dlg.open()

    def go_back(self):
        self.manager.transition = SlideTransition(direction="right")
        self.manager.current = "home"


class ResultadosScreen(Screen):
    _rows = []
    _pending_muestra = None

    def load_data(self, open_form_for=None):
        self._pending_muestra = open_form_for
        app = MDApp.get_running_app()
        # Botón "+" siempre visible en resultados (todos los roles pueden crear)
        self.ids.toolbar_r.right_action_items = [
            ["plus-circle-outline", lambda x: self.new_resultado()]
        ]
        self.ids.list_resultados.clear_widgets()
        threading.Thread(target=self._fetch, daemon=True).start()

    def _fetch(self):
        try:
            rows = db.get_resultados()
            Clock.schedule_once(lambda dt: self._populate(rows))
        except Exception as e:
            msg = str(e)
            Clock.schedule_once(lambda dt: Snackbar(text=msg).open())

    def _populate(self, rows):
        self._rows = rows
        self._render(rows)
        if self._pending_muestra:
            pre = self._pending_muestra
            self._pending_muestra = None
            Clock.schedule_once(lambda dt: self._form(None, pre_muestra=pre), 0.4)

    def _render(self, rows):
        lst = self.ids.list_resultados
        lst.clear_widgets()
        if not rows:
            lst.add_widget(TwoLineListItem(
                text="Sin resultados",
                secondary_text="No hay resultados registrados"
            ))
            return
        for r in rows:
            item = TwoLineListItem(
                text=f"#{r['id_resultado']}  Muestra #{r['id_muestra']} · {r.get('resultado','')}",
                secondary_text=f"{r.get('fecha_resultado','')} · Doc: {r.get('documento','?')}",
            )
            item.bind(on_release=lambda x, row=dict(r): self.show_menu(row))
            lst.add_widget(item)

    def filter_list(self, q):
        q = q.lower()
        filtered = [r for r in self._rows
                    if q in str(r.get("documento", "")).lower()
                    or q in str(r.get("id_muestra", "")).lower()]
        self._render(filtered)

    def show_menu(self, row):
        d = MDDialog(
            title=f"Resultado #{row['id_resultado']}",
            text=(f"Muestra: #{row['id_muestra']}\n"
                  f"Fecha: {row.get('fecha_resultado','')}\n"
                  f"Veredicto: {row.get('resultado','')}\n"
                  f"Doc cliente: {row.get('documento','?')}"),
            buttons=[
                MDFlatButton(text="✏ Editar",
                             on_release=lambda x: (d.dismiss(), self._form(row))),
                MDFlatButton(text="Cerrar", on_release=lambda x: d.dismiss()),
            ]
        )
        d.open()

    def new_resultado(self):
        self._form(None)

    def _form(self, row, pre_muestra=None):
        app = MDApp.get_running_app()
        content = MDBoxLayout(
            orientation="vertical", spacing="6dp",
            padding=("4dp", 0), adaptive_height=True
        )
        fields = {}
        today = str(date.today())

        pre_id  = str(pre_muestra["id_muestra"]) if pre_muestra else ""
        pre_doc = str(pre_muestra["documento"])  if pre_muestra else ""

        defs = [
            ("id_muestra",      "ID Muestra *",                       pre_id),
            ("idCliente",       "Documento cliente *",                 pre_doc),
            ("fecha_resultado", "Fecha resultado * (AAAA-MM-DD)",      today),
            ("id_encargado",    "ID Encargado (auto)",                 str(app.user["id"])),
            ("conductividad",   "Conductividad *",                     ""),
            ("cloro",           "Cloro *",                             ""),
            ("turbiedad",       "Turbiedad *",                         ""),
            ("color",           "Color *",                             ""),
            ("coliformes",      "Coliformes *",                        ""),
            ("ecoli",           "E. Coli *",                           ""),
            ("resultado",       "Veredicto (APTO / NO APTO)",          "APTO"),
        ]

        for key, hint, default in defs:
            fld = MDTextField(hint_text=hint, mode="rectangle",
                              size_hint_y=None, height="48dp")
            fld.text = str(row.get(key) or "") if row else default
            fields[key] = fld
            content.add_widget(fld)

        scroll = MDScrollView(size_hint_y=None, height="400dp")
        scroll.add_widget(content)

        def save(x):
            d = {k: w.text for k, w in fields.items()}
            d["id_encargado"] = str(app.user["id"])
            required = ["id_muestra", "idCliente", "fecha_resultado",
                        "conductividad", "cloro", "turbiedad",
                        "color", "coliformes", "ecoli"]
            missing = [k for k in required if not d.get(k)]
            if missing:
                Snackbar(text=f"Faltan: {', '.join(missing)}").open()
                return
            try:
                if row:
                    db.update_resultado(row["id_resultado"], d)
                    Snackbar(text="Resultado actualizado ✓").open()
                else:
                    db.create_resultado(d)
                    Snackbar(text="Resultado registrado ✓").open()
                dialog.dismiss()
                self.load_data()
            except Exception as e:
                Snackbar(text=str(e)).open()

        dialog = MDDialog(
            title="Editar Resultado" if row else "Nuevo Resultado",
            type="custom",
            content_cls=scroll,
            buttons=[
                MDFlatButton(text="Cancelar", on_release=lambda x: dialog.dismiss()),
                MDRaisedButton(text="Guardar", on_release=save)
            ]
        )
        dialog.open()

    def go_back(self):
        self.manager.transition = SlideTransition(direction="right")
        self.manager.current = "home"


# ══════════════════════════════════════════════════════════════════════════════
#  APP
# ══════════════════════════════════════════════════════════════════════════════

class H2OLabApp(MDApp):
    user = None

    def build(self):
        self.theme_cls.primary_palette  = "Blue"
        self.theme_cls.accent_palette   = "Cyan"
        self.theme_cls.theme_style      = "Dark"
        self.title = "H2O-LAB"
        return Builder.load_string(KV)


if __name__ == "__main__":
    H2OLabApp().run()
