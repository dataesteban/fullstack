"""Envíos en curso: uno por operación y registro, aunque se salga de la pantalla que lo hizo."""

from collections import namedtuple

from ..core.errors import ConnectionFailed

NEEDS_CONNECTION = "Sin conexión: para editar, eliminar, exportar o registrar resultados se necesita conexión."

# Pantalla que espera la respuesta: la última que abrió el registro
Follower = namedtuple("Follower", "screen button on_success on_error")


class Submission:
    def __init__(self, snapshot):
        # Lo enviado, para volver a mostrarlo si el formulario se abre de nuevo
        self.snapshot = snapshot
        self.follower = None


class Outbox:
    def __init__(self, ctx):
        self._ctx = ctx
        self._pending = {}

    def find(self, key):
        return self._pending.get(key)

    def reserve(self, key, snapshot=None):
        """False si ya hay un envío con esa clave."""
        if key in self._pending:
            return False
        self._pending[key] = Submission(snapshot)
        return True

    def send(self, key, work, committed=None):
        """Envío que necesita conexión: corre work() en segundo plano."""
        def start(done):
            def explain(result, error):
                # El tiempo agotado es otro caso: el servidor pudo haber guardado
                if type(error) is ConnectionFailed:
                    error = ConnectionFailed(NEEDS_CONNECTION)
                done(result, error)

            self._ctx.tasks.run(work, explain)

        self.launch(key, start, committed)

    def launch(self, key, start, committed=None, report=None):
        """start(done) hace el envío y llama done(resultado, error).

        committed(resultado) corre cuando el servidor confirma, se esté o no en la pantalla; report(error),
        si falla y ya no hay pantalla que lo atienda.
        """
        submission = self._pending[key]

        def done(result, error):
            # Al cerrar la sesión la respuesta ya no le corresponde a nadie
            if self._pending.get(key) is not submission:
                return
            del self._pending[key]
            if error is None:
                self._ctx.shell.set_online(True)
                if committed:
                    committed(result)
            self._answer(submission.follower, result, error, report or self._ctx.report_error)

        start(done)

    def clear(self):
        self._pending = {}

    def _answer(self, follower, result, error, report):
        watching = follower is not None and follower.screen.active
        if watching:
            follower.screen.set_sending(follower.button, False)
        if error is None:
            if watching:
                follower.on_success(result)
        elif watching and follower.on_error:
            follower.on_error(error)
        else:
            report(error)
