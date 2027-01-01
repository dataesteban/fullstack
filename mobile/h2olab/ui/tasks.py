"""Peticiones fuera del hilo de la interfaz."""

import logging
import threading

from ..core.errors import ApiError

logger = logging.getLogger("h2olab")


def start_thread(job):
    threading.Thread(target=job, daemon=True).start()


class TaskRunner:
    """Ejecuta work() en segundo plano y entrega done(resultado, error) en el hilo de la interfaz."""

    def __init__(self, post, execute=start_thread):
        self._post = post
        self._execute = execute
        self._running = set()

    def run(self, work, done, key=None):
        """Devuelve False si ya hay una petición con esa clave: un segundo toque no repite el envío."""
        if key is not None:
            if key in self._running:
                return False
            self._running.add(key)

        def job():
            try:
                result, error = work(), None
            except ApiError as failure:
                result, error = None, failure
            except Exception:  # un fallo inesperado no se muestra crudo ni tumba la app
                logger.exception("Fallo al atender una petición")
                result, error = None, ApiError("Tuvimos un problema. Intente de nuevo.")
            self._post(lambda: deliver(result, error))

        def deliver(result, error):
            self._running.discard(key)
            done(result, error)

        self._execute(job)
        return True
