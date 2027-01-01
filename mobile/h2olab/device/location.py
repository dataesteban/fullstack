"""Ubicación por GPS con plyer. Si no hay GPS o se niega el permiso, se escribe a mano."""

from kivy.clock import Clock, mainthread
from kivy.utils import platform

FIX_TIMEOUT_SECONDS = 25
PERMISSIONS = ("android.permission.ACCESS_FINE_LOCATION", "android.permission.ACCESS_COARSE_LOCATION")


class GpsLocator:
    """Entrega una sola lectura: on_fix(latitud, longitud, altitud) o on_fail(motivo)."""

    def __init__(self):
        self._on_fix = None
        self._on_fail = None
        self._timeout = None

    def locate(self, on_fix, on_fail):
        self.cancel()
        self._on_fix, self._on_fail = on_fix, on_fail
        if platform != "android":
            self._fail("Este equipo no tiene GPS: escriba la ubicación.")
            return
        from android.permissions import request_permissions
        request_permissions(list(PERMISSIONS), self._on_permissions)

    def cancel(self):
        """Apaga el GPS y olvida a quien esperaba la lectura."""
        if self._timeout is not None:
            self._timeout.cancel()
            self._timeout = None
            self._stop_gps()
        self._on_fix = self._on_fail = None

    @mainthread
    def _on_permissions(self, _permissions, granted):
        # Basta con la ubicación aproximada o la precisa
        if not any(granted):
            self._fail("No se dio permiso de ubicación: escríbala a mano.")
            return
        if self._on_fix is None:
            return
        try:
            from plyer import gps
            gps.configure(on_location=self._on_location)
            gps.start(minTime=1000, minDistance=0)
        except Exception:  # plyer lanza excepciones de Java de tipos variados
            self._fail("No fue posible usar el GPS: escriba la ubicación.")
            return
        self._timeout = Clock.schedule_once(
            lambda _dt: self._fail("No hay señal de GPS: escriba la ubicación."), FIX_TIMEOUT_SECONDS
        )

    @mainthread
    def _on_location(self, **reading):
        on_fix = self._on_fix
        if on_fix is None:
            return
        self.cancel()
        on_fix(reading.get("lat"), reading.get("lon"), reading.get("altitude"))

    def _fail(self, reason):
        on_fail = self._on_fail
        self.cancel()
        if on_fail is not None:
            on_fail(reason)

    @staticmethod
    def _stop_gps():
        try:
            from plyer import gps
            gps.stop()
        except Exception:  # detener un GPS que no arrancó no debe tumbar la app
            pass
