"""Pila de pantallas y regla del botón atrás."""

from collections import namedtuple

Route = namedtuple("Route", "name params")

HOME = "home"
LOGIN = "login"
TAB_ROOTS = ("home", "samples", "results", "queue", "more")
FORMS = ("sample_form", "result_form", "record_form")
ADMIN_SCREENS = ("records", "record_form")
# Parámetros que identifican a qué registro apunta una ruta
ID_PARAMS = ("sample_id", "result_id", "module")


class Navigator:
    """Guarda por dónde se llegó; on_change(route) dibuja la pantalla."""

    def __init__(self, on_change):
        self._on_change = on_change
        self.stack = []

    @property
    def current(self):
        return self.stack[-1]

    def open(self, name, **params):
        """Volver a un registro ya visitado regresa a él en vez de apilarlo otra vez."""
        target = _identify(name, params)
        for index, route in enumerate(self.stack):
            if target[1] and _identify(*route) == target:
                del self.stack[index:]
                break
        self.stack.append(Route(name, params))
        self._on_change(self.current)

    def replace(self, name, **params):
        if self.stack:
            self.stack.pop()
        self.open(name, **params)

    def reset(self, name, **params):
        self.stack = []
        self.open(name, **params)

    def refresh(self):
        self._on_change(self.current)

    def drop(self, key, value):
        """Quita las pantallas de un registro que ya no existe y muestra la anterior."""
        self.stack = [route for route in self.stack if route.params.get(key) != value]
        if not self.stack:
            self.stack = [Route(HOME, {})]
        self._on_change(self.current)

    def back(self):
        """True si retrocedió; False si ya no hay a dónde y debe actuar el sistema."""
        if len(self.stack) > 1:
            self.stack.pop()
            self._on_change(self.current)
            return True
        if self.current.name in TAB_ROOTS and self.current.name != HOME:
            self.reset(HOME)
            return True
        return False


def requires_admin(route):
    """Módulos administrativos y registro de muestras nuevas."""
    new_sample = route.name == "sample_form" and "sample" not in route.params
    return route.name in ADMIN_SCREENS or new_sample


def _identify(name, params):
    return name, tuple(params.get(key) for key in ID_PARAMS if params.get(key) is not None)
