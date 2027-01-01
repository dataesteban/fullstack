"""Hallazgos de la revisión H5 ronda 1 (progress/review_H5_r1.md)."""

import unittest

import customtkinter as ctk

from tests import load_fake_api
from tests.test_app import AppTestCase, SECONDARY, VALUES

from h2olab.core.errors import ApiError

from labdesk import widgets
from labdesk.views.auth import BAD_ADDRESS
from labdesk.window import ROLE_CHANGED, ROLE_CHANGED_KEEPING_FORM

fakes = load_fake_api()
FORBIDDEN = (403, {"mensaje": "No tiene permiso para esta acción."})


def get_box(widget):
    x, y = widget.winfo_rootx(), widget.winfo_rooty()
    return x, y, x + widget.winfo_width(), y + widget.winfo_height()


def overlaps(first, second):
    a, b = get_box(first), get_box(second)
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


class ReviewTestCase(AppTestCase):
    def open_new_record(self, module="clientes"):
        self.open_module(module)
        self.app.click(self.app.view.new_button)
        self.app.wait_view("record_form")

    def register_result(self):
        self.open_route("samples")
        self.app.row_action(1, "register")
        self.app.wait_view("result_form")
        for name, value in VALUES.items():
            self.app.type(name, value)

    def resize(self, width, height):
        self.window.geometry(f"{width}x{height}")
        self.app.pump(0.8)

    def list_tab_stops(self):
        stops, widget = [], self.window
        for _ in range(300):
            widget = widget.tk_focusNext()
            if widget is None or widget in stops:
                break
            stops.append(widget)
        return stops


class NoticeTest(ReviewTestCase):
    def test_error_notice_never_covers_the_save_button(self):
        self.enter()
        self.open_new_record()
        self.resize(760, 480)

        self.app.click(self.app.view.save_button)
        self.app.reveal(self.app.view.save_button)
        self.app.pump(0.3)

        banner = self.window.notifier._banner
        self.assertFalse(overlaps(banner, self.app.view.save_button))
        self.assertFalse(overlaps(banner, self.app.view.page._parent_frame))
        self.app.assert_visible(self.app.view.save_button)

    def test_error_notice_stays_behind_when_the_screen_changes(self):
        self.enter()
        self.server.fail_next[("GET", "/api/muestras")] = (429, {"mensaje": "Espere un minuto."})
        self.app.nav("samples")
        self.app.wait_notice("Espere un minuto.")

        self.open_route("results")

        self.assertIsNone(self.app.notice)


class ResizeTest(ReviewTestCase):
    def test_result_form_rearranges_when_the_window_shrinks_and_keeps_what_was_typed(self):
        self.enter()
        self.register_result()
        view = self.app.view
        view.fields["cloro"].focus()
        self.app.pump()

        for size in ((760, 480), (1280, 760), (760, 480)):
            self.resize(*size)
            with self.subTest(size=size):
                self.assertIs(self.app.view, view)
                self.assertEqual(view.fields["cloro"].get(), "0,1")
                right = get_box(view.page._parent_canvas)[2]
                for key, mark in view.marks.items():
                    self.assertTrue(mark.winfo_ismapped(), key)
                    self.assertGreaterEqual(mark.winfo_width(), mark.winfo_reqwidth() - 2, f"{key} sin espacio")
                    self.assertLessEqual(get_box(mark)[2], right, key)
        self.assertIs(self.window.focus_lastfor().master, view.fields["cloro"].entry)

    def test_home_tiles_do_not_cut_their_text_at_the_minimum_width(self):
        self.enter()
        self.resize(760, 480)

        for tile in self.app.view.tiles.values():
            for label in tile.winfo_children():
                if isinstance(label, ctk.CTkLabel):
                    self.assertGreaterEqual(label.winfo_width(), label.winfo_reqwidth(), label.cget("text"))

    def test_forms_change_columns_with_the_width(self):
        self.enter()
        self.open_new_record("usuarios")
        self.app.type("name", "PRUEBA a medias")

        self.resize(760, 480)
        narrow = {field.grid_info()["column"] for field in self.app.view.fields.values()}
        self.resize(1280, 760)
        wide = {field.grid_info()["column"] for field in self.app.view.fields.values()}

        self.assertEqual((narrow, wide), ({0}, {0, 1}))
        self.assertEqual(self.app.view.fields["name"].get(), "PRUEBA a medias")


class KeyboardTrapTest(ReviewTestCase):
    def test_each_button_is_a_single_tab_stop(self):
        self.enter()

        inner = [str(stop) for stop in self.list_tab_stops() if isinstance(stop.master, widgets.Button)]

        self.assertEqual(inner, [])

    def test_dialog_keeps_the_keyboard_until_it_is_answered(self):
        self.enter()
        self.open_route("samples")
        self.app.row_action(1, "delete")
        self.app.wait(lambda: self.app.dialog, "la confirmación")
        dialog = self.app.dialog
        # Al abrir, el foco está en el botón que responde a Enter, no en su etiqueta interna
        self.app.wait(lambda: self.window.focus_lastfor() is dialog.cancel_button, "el foco en Cancelar")

        self.app.press_key(dialog.cancel_button, "<Tab>")
        self.assertIs(self.window.focus_lastfor(), dialog.confirm_button)
        self.app.press_key(dialog.confirm_button, "<Tab>")
        self.assertIs(self.window.focus_lastfor(), dialog.cancel_button)
        self.app.press_key(dialog.cancel_button, "<F5>")
        self.assertIs(self.app.dialog, dialog)
        self.app.press_key(dialog.cancel_button, "<Escape>")

        self.assertIsNone(self.app.dialog)
        self.assertEqual(self.server.count("DELETE", "/api/muestras/1"), 0)

    def test_dialog_does_not_survive_its_screen(self):
        self.enter()
        self.open_route("samples")
        self.app.row_action(1, "delete")
        self.app.wait(lambda: self.app.dialog, "la confirmación")

        self.window.navigate("results")
        self.app.pump(0.2)

        self.assertIsNone(self.app.dialog)

    def test_asking_twice_shows_one_dialog(self):
        self.enter()
        self.open_new_record()
        self.app.type("documento", "888")

        self.window.reload()
        self.window.reload()
        self.window.navigate("home")
        self.app.pump(0.2)

        dialogs = [child for child in self.window.winfo_children() if type(child).__name__ == "ConfirmDialog"]
        self.assertEqual(len(dialogs), 1)

    def test_closing_with_a_half_written_form_asks_first(self):
        self.enter()
        self.open_new_record()
        self.app.type("documento", "888")

        self.window.request_close()
        self.app.wait(lambda: self.app.dialog, "la pregunta")

        self.assertTrue(self.window.winfo_exists())
        self.assertEqual(self.app.dialog.confirm_button.cget("text"), "Cerrar")


class ProfileTest(ReviewTestCase):
    def leave_and_return(self):
        """Como pasar a otro programa y volver."""
        for focused in (False, True):
            self.window.has_focus = lambda focused=focused: focused
            self.app.pump(0.7)

    def test_f5_brings_the_new_role_at_most_once_a_minute(self):
        self.enter(SECONDARY)
        self.server.users[1]["Tipo_usuario"] = 2

        self.app.press_key(self.window, "<F5>")
        self.app.wait(lambda: "clientes" not in self.window.shell.items, "el menú nuevo")
        self.assertEqual(self.app.notice, ROLE_CHANGED)
        self.app.press_key(self.window, "<F5>")
        self.leave_and_return()

        self.assertEqual(self.server.count("GET", "/api/perfil"), 1)

    def test_coming_back_to_the_window_brings_the_new_role(self):
        self.enter(SECONDARY)
        self.server.users[1]["Tipo_usuario"] = 2

        self.leave_and_return()

        self.app.wait(lambda: "clientes" not in self.window.shell.items, "el menú nuevo")

    def test_403_on_save_keeps_the_form_and_blocks_saving(self):
        self.enter(SECONDARY)
        self.open_new_record()
        self.app.type("documento", "888")
        self.app.type("NombreCompleto", "PRUEBA a medias")
        self.server.users[1]["Tipo_usuario"] = 2
        self.server.fail_next[("POST", "/api/clientes")] = FORBIDDEN

        self.app.click(self.app.view.save_button)
        self.app.wait(lambda: "clientes" not in self.window.shell.items, "el menú nuevo")
        self.app.view.save()

        self.assertEqual(self.app.route, "record_form")
        self.assertEqual(self.app.view.fields["NombreCompleto"].get(), "PRUEBA a medias")
        self.assertEqual(self.app.view.save_button.cget("state"), "disabled")
        self.assertEqual(self.app.notice, ROLE_CHANGED_KEEPING_FORM)
        self.assertEqual(self.server.count("POST", "/api/clientes"), 1)


class LoweredRoleTest(ReviewTestCase):
    """Con un formulario a medias, un administrador pasa a administrativo."""

    def lower_role(self):
        self.server.users[1]["Tipo_usuario"] = 2
        self.app.press_key(self.window, "<F5>")
        self.app.wait(lambda: "clientes" not in self.window.shell.items, "el menú nuevo")

    def leave_discarding(self):
        self.app.confirm()
        self.app.pump(0.3)

    def test_top_bar_shows_the_new_role(self):
        self.enter(SECONDARY)
        self.open_new_record()
        self.app.type("documento", "888")

        self.lower_role()

        self.assertEqual(self.window.shell.identity[1].cget("text"), "Administrativo")
        self.assertEqual(self.app.route, "record_form")

    def test_cancel_after_a_403_goes_home_instead_of_the_module(self):
        self.enter(SECONDARY)
        self.open_new_record("encargados")
        self.app.type("Nombre_completo", "PRUEBA a medias")
        self.server.users[1]["Tipo_usuario"] = 2
        self.app.view.reject_fields(ApiError("No tiene permiso.", 403))
        self.app.wait(lambda: "clientes" not in self.window.shell.items, "el menú nuevo")

        self.window.navigate("records", module="encargados")
        self.leave_discarding()

        self.assertEqual(self.app.route, "home")
        self.assertFalse(hasattr(self.app.view, "new_button"))

    def test_leaving_a_new_sample_after_f5_goes_home(self):
        self.enter(SECONDARY)
        self.open_route("samples")
        self.app.click(self.app.view.new_button)
        self.app.wait_view("sample_form")
        self.app.type("punto_muestreo", "PRUEBA a medias")

        self.lower_role()
        self.leave_discarding()

        self.assertEqual(self.app.route, "home")


class MinimizedCloseTest(ReviewTestCase):
    def test_closing_while_minimized_brings_the_window_back_with_the_question(self):
        self.enter()
        self.open_new_record()
        self.app.type("documento", "888")
        self.window.iconify()
        self.app.pump(0.3)

        self.window.request_close()
        self.app.wait(lambda: self.app.dialog, "la pregunta")

        self.assertEqual(self.window.state(), "normal")


class MessageTest(ReviewTestCase):
    def test_preview_failure_uses_the_common_server_message(self):
        self.server.fail_next[("POST", "/api/resultados/vista-previa")] = (500, {"mensaje": "SQL roto",
                                                                                "idError": "e5f6"})
        self.enter()
        self.register_result()

        message = lambda: self.app.view.summary.message.cget("text")
        self.app.wait(lambda: "e5f6" in message(), "el mensaje")

        self.assertEqual(message(), "Tuvimos un problema. Intente de nuevo. Código de soporte: e5f6.")

    def test_address_that_is_not_one_marks_the_field(self):
        self.app.wait(lambda: self.app.route == "login", "el ingreso")
        self.app.click(self.app.view.settings_button)
        self.app.wait(lambda: self.app.route == "settings", "los ajustes")

        for button in (self.app.view.test_button, self.app.view.save_button):
            for address in ("[", "http://"):
                self.app.type("server", address)
                self.app.click(button)
                with self.subTest(button=button.cget("text"), address=address):
                    self.assertEqual(self.app.view.fields["server"].error, BAD_ADDRESS)
                    self.assertEqual(self.app.route, "settings")
        self.assertEqual(self.server.calls, [])


if __name__ == "__main__":
    unittest.main()
