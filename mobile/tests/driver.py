"""Maneja la app en una ventana de 390x844 con toques reales. Lo usan las pruebas y los recorridos."""

import os
import traceback

os.environ.setdefault("KIVY_NO_ARGS", "1")
os.environ.setdefault("KIVY_NO_FILELOG", "1")
os.environ.setdefault("KIVY_LOG_MODE", "PYTHON")

from kivy.config import Config  # noqa: E402

Config.set("graphics", "width", "390")
Config.set("graphics", "height", "844")
Config.set("graphics", "resizable", "0")
# En el teléfono el atrás en Inicio sale de la app; aquí se sigue probando
Config.set("kivy", "exit_on_escape", "0")
Config.set("input", "mouse", "mouse,disable_multitouch")
# Con Python 3.14 los proveedores táctiles de Windows fallan al cerrar y aquí no se usan
for provider in ("wm_touch", "wm_pen"):
    Config.remove_option("input", provider)

from kivy.clock import Clock  # noqa: E402
from kivy.core.window import Window  # noqa: E402
from kivy.base import EventLoop  # noqa: E402
from kivy.input.motionevent import MotionEvent  # noqa: E402
from kivy.metrics import Metrics  # noqa: E402
from kivy.uix.scrollview import ScrollView  # noqa: E402

from h2olab.ui.app import BACK_KEY, H2OLabApp  # noqa: E402

# Con el escalado de Windows la ventana tiene más píxeles: así sigue midiendo 390 x 844 dp
Metrics.density = Window.width / 390
Metrics.fontscale = 1


# Fracción de cada pausa: la app no anima las transiciones y las respuestas se esperan con wait_for
PACE = 0.6


class _Touch(MotionEvent):
    """Un dedo simulado que pasa por el mismo camino que uno real."""

    def __init__(self, x, y):
        width, height = Window.size
        super().__init__("driver", 1, {"x": x / (width - 1), "y": y / (height - 1)}, is_touch=True, type_id="touch")
        self.profile = ["pos"]

    def depack(self, args):
        self.sx, self.sy = args["x"], args["y"]
        super().depack(args)

    def touch_down(self):
        EventLoop.post_dispatch_input("begin", self)

    def touch_move(self, x, y):
        width, height = Window.size
        self.move({"x": x / (width - 1), "y": y / (height - 1)})
        EventLoop.post_dispatch_input("update", self)

    def touch_up(self):
        EventLoop.post_dispatch_input("end", self)


class Driver:
    def __init__(self, ctx, shots_dir=None, prefix=""):
        self.ctx = ctx
        self.shots_dir = shots_dir
        self.prefix = prefix
        self.taps = 0
        self.waits_for_requests = False
        self._requests = 0

    def wait_for_requests(self):
        """Contra un servidor real las pausas fijas no bastan: cada acción espera a que no haya peticiones."""
        run = self.ctx.tasks.run

        def tracked(work, done, key=None):
            def finish(result, error):
                self._requests -= 1
                done(result, error)

            accepted = run(work, finish, key)
            self._requests += int(accepted)
            return accepted

        self.ctx.tasks.run = tracked
        self.waits_for_requests = True

    def idle(self, timeout=20):
        waited = 0.0
        while self._requests and waited < timeout:
            yield 0.2
            waited += 0.2

    def _await_target(self, test_id, timeout=15):
        waited = 0.0
        while self.waits_for_requests and waited < timeout and (self._requests or not self.exists(test_id)):
            yield 0.2
            waited += 0.2

    # Búsqueda

    def _walk(self, widget):
        yield widget
        for child in reversed(widget.children):
            yield from self._walk(child)

    def find_all(self, test_id):
        # Las ventanas emergentes van primero: son las que reciben el toque
        return [w for root in Window.children for w in self._walk(root) if getattr(w, "test_id", None) == test_id]

    def find(self, test_id):
        found = self.find_all(test_id)
        if not found:
            raise AssertionError(f"No está en pantalla: {test_id}\n{self.texts()}")
        return found[0]

    def exists(self, test_id):
        return bool(self.find_all(test_id))

    def texts(self):
        """Todo el texto visible."""
        return "\n".join(str(w.text) for root in Window.children for w in self._walk(root)
                         if hasattr(w, "text") and w.text and getattr(w, "font_name", "") != "Icons")

    def expect(self, fragment):
        if fragment not in self.texts():
            raise AssertionError(f"No se ve el texto: {fragment}\n--- en pantalla ---\n{self.texts()}")

    def expect_absent(self, fragment):
        if fragment in self.texts():
            raise AssertionError(f"No debía verse: {fragment}")

    # Acciones; son generadores porque la interfaz necesita ciclos para dibujarse

    def tap(self, test_id, wait=0.35):
        yield from self._await_target(test_id)
        widget = self.find(test_id)
        parent = widget.parent
        while parent is not None and parent is not parent.parent:
            if isinstance(parent, ScrollView):
                if parent.children and parent.children[0].height > parent.height:
                    parent.scroll_to(widget, padding=8, animate=False)
                break
            parent = parent.parent
        yield 0.15
        x, y = widget.to_window(*widget.center)
        if not (0 <= x <= Window.width and 0 <= y <= Window.height):
            raise AssertionError(f"{test_id} queda fuera de la pantalla: {x:.0f},{y:.0f}")
        touch = _Touch(x, y)
        touch.touch_down()
        yield 0.05
        touch.touch_up()
        self.taps += 1
        yield wait
        if self.waits_for_requests:
            yield from self.idle()

    def drag_up(self, distance=200):
        """Desplaza el contenido arrastrando desde el centro de la pantalla."""
        x, y = Window.width / 2, Window.height / 2
        touch = _Touch(x, y)
        touch.touch_down()
        yield 0.1
        for step in range(1, 6):
            touch.touch_move(x, y + distance * step / 5)
            yield 0.1
        touch.touch_up()
        yield 0.4

    def type(self, test_id, text):
        """Toca el campo y escribe; escribir no cuenta como toque."""
        yield from self.tap(test_id, 0.15)
        field = self.find(test_id)
        if not field.focus:
            raise AssertionError(f"El toque no dio el foco a {test_id}")
        field.text = text
        yield 0.1

    def back(self, wait=0.4):
        consumed = Window.dispatch("on_keyboard", BACK_KEY, 1, None, [])
        yield wait
        return consumed

    def wait_for(self, fragment, timeout=15):
        waited = 0.0
        while fragment not in self.texts() or (self._requests and waited <= timeout):
            if waited > timeout:
                self.expect(fragment)
            yield 0.2
            waited += 0.2

    def shot(self, name):
        yield 0.4
        if self.shots_dir:
            os.makedirs(self.shots_dir, exist_ok=True)
            target = os.path.abspath(os.path.join(self.shots_dir, f"{self.prefix}{name}.png"))
            # Se dibuja antes de leer: el búfer tras mostrar un cuadro no está garantizado
            Window.dispatch("on_draw")
            saved = Window.screenshot(name=target)
            if os.path.exists(target):
                os.remove(target)
            os.rename(saved, target)


def run_scenario(driver, scenario):
    """Corre la app y el guion; devuelve None o el texto del fallo."""
    outcome = {"error": "El guion no terminó."}
    app = H2OLabApp(driver.ctx)
    steps = scenario(driver)

    def advance(_dt):
        try:
            delay = next(steps)
        except StopIteration:
            outcome["error"] = None
            app.stop()
        except Exception:  # se informa al terminar la app
            outcome["error"] = traceback.format_exc()
            app.stop()
        else:
            Clock.schedule_once(advance, delay * PACE)

    Clock.schedule_once(advance, 1.0)
    app.run()
    return outcome["error"]
