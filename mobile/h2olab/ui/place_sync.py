"""Descarga en segundo plano los departamentos y municipios que falten por guardar."""

from kivy.clock import Clock

from ..core import roles

# La API admite 60 peticiones por minuto y usuario: así queda la mitad para la persona
SPACING_SECONDS = 2


class PlaceSync:
    def __init__(self, ctx, catalog, schedule=Clock.schedule_once):
        self._ctx = ctx
        self._catalog = catalog
        self._schedule = schedule
        self._running = False

    def start(self):
        """Solo para quien registra muestras. Si una petición falla, se retoma en la siguiente llamada."""
        if not self._running and self._ctx.session.is_open and roles.is_admin(self._ctx.user):
            self._running = True
            self._fetch_next()

    def _fetch_next(self):
        api, catalog = self._ctx.api, self._catalog
        department = catalog.find_missing_department()
        if not catalog.list_departments():
            work, keep = api.list_departments, catalog.save_departments
        elif department is not None:
            work = lambda: api.list_municipalities(department)  # noqa: E731
            keep = lambda rows: catalog.save_municipalities(department, rows)  # noqa: E731
        else:
            self._running = False
            return
        generation = self._ctx.session.generation

        def done(rows, error):
            if error or not rows or generation != self._ctx.session.generation:
                self._running = False
                return
            keep(rows)
            self._schedule(lambda _dt: self._fetch_next(), SPACING_SECONDS)

        self._ctx.tasks.run(work, done)
