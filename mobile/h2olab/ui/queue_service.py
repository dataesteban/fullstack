"""Envío de las muestras guardadas: una a la vez y en orden, mientras la app está abierta."""

import logging
import uuid
from types import SimpleNamespace

from kivy.clock import Clock

from ..core import notices
from ..core.api import LabApi
from ..core.errors import ApiError, ConnectionFailed, ResponseTimeout
from ..offline import policy
from ..offline.store import PENDING, REJECTED

logger = logging.getLogger("h2olab")

FORBIDDEN = 403
STILL_OFFLINE = "Todavía no hay conexión. Las muestras siguen guardadas."
SERVER_NOT_READY = "El servidor no pudo recibirlas. Siguen guardadas y se reintentará."
POSTPONED = "El servidor no ha podido recibirla. Se reintentará más tarde."
BEING_SENT = "Ya se está enviando: no se puede descartar. Espere la respuesta del servidor."
NOT_WRITTEN = "No fue posible cambiar lo guardado en el teléfono. La muestra se conserva."


class QueueService:
    def __init__(self, ctx, store, transport, schedule=Clock.schedule_once):
        self._timer = None
        self._ctx = ctx
        self._store = store
        self._transport = transport
        self._schedule = schedule
        self.sending_key = None
        self._settling = False
        self.reset()

    def reset(self):
        """Al cerrar la sesión nadie queda esperando ni hay reintentos programados."""
        self._waiting = {}
        # Claves que en esta vuelta se dejan atrás para no detener a las demás
        self._postponed = set()
        self._failures = 0
        self._cancel_timer()
        self._sent = self._rejected = 0
        self._manual = False

    # Consulta

    def list_items(self):
        """Solo lo de quien está dentro, en este servidor."""
        if not self._ctx.session.is_open:
            return []
        return self._store.list_items(*self.get_owner())

    def get_owner(self):
        return self._ctx.settings.server_url, self._ctx.user["id"]

    def find(self, key):
        return next((item for item in self.list_items() if item["key"] == key), None)

    def count_damaged(self):
        return self._store.count_damaged()

    def has_others_waiting(self, key):
        return any(item["state"] == PENDING and item["key"] != key for item in self.list_items())

    def list_other_accounts(self):
        """Lo guardado por otras cuentas de este servidor: de ellas solo se muestra cuántas son."""
        if not self._ctx.session.is_open:
            return []
        server, user_id = self.get_owner()
        return [item for item in self._store.list_server_items(server) if item["user_id"] != user_id]

    # Cambios
    # El archivo de una muestra se borra en dos casos: el servidor la confirmó o la persona pidió descartarla.
    # Todo borrado pasa por _delete.

    def add(self, item):
        self._store.save(item)
        self._announce_change()

    def discard(self, key):
        """Solo con la confirmación de la persona. Lo que se está enviando no se descarta."""
        if key == self.sending_key:
            self._warn(BEING_SENT)
            return
        if not self._delete(key):
            self._warn(NOT_WRITTEN)
        self._announce_change()

    def discard_other_accounts(self):
        for item in self.list_other_accounts():
            self.discard(item["key"])

    def save_as_new(self, key):
        """La clave ya se usó: sale como otra muestra. La clave cambia en el mismo archivo, sin copia."""
        item = self.find(key)
        if not item:
            return
        renewed = {**item, "key": str(uuid.uuid4()), "state": PENDING, "error": "", "fields": {}, "status": None}
        if self._rewrite(renewed):
            self.flush(manual=True)
        else:
            self._warn(NOT_WRITTEN)

    def retry(self, key):
        item = self.find(key)
        if not item:
            return
        if self._rewrite({**item, "state": PENDING, "error": "", "fields": {}, "status": None, "failures": 0}):
            self.flush(manual=True)
        else:
            self._warn(NOT_WRITTEN)

    def _delete(self, key):
        try:
            self._store.remove(key)
            return True
        except OSError:
            logger.exception("No se pudo borrar una muestra guardada")
            return False

    def _rewrite(self, item):
        try:
            self._store.save(item)
            return True
        except OSError:
            logger.exception("No se pudo actualizar una muestra guardada")
            return False

    def _warn(self, message):
        self._ctx.notifier.show(notices.Notice(notices.RULE, message))

    # Envío

    def deliver(self, key, done):
        """done(muestra, error) cuando esa muestra se procese o el envío se detenga antes."""
        self._waiting[key] = done
        self.flush()

    def flush(self, manual=False):
        if manual:
            self._manual, self._failures = True, 0
        if self.sending_key is None and not self._settling and self._ctx.session.is_open:
            self._cancel_timer()
            self._postponed.clear()
            self._send_next()

    def _send_next(self):
        item = next((entry for entry in self.list_items()
                     if entry["state"] == PENDING and entry["key"] not in self._postponed), None)
        if item is None:
            self._end_round()
            return
        generation = self._ctx.session.generation
        # Servidor y token quedan fijos: si cambia la sesión, nunca sale con la de otra persona
        api = LabApi(self._transport, SimpleNamespace(server_url=item["server"]),
                     SimpleNamespace(token=self._ctx.session.token))
        self.sending_key = item["key"]
        self._announce_change()

        def done(saved, error):
            self.sending_key = None
            self._settle(item, generation, saved, error)

        self._ctx.tasks.run(lambda: api.save_sample(item["payload"], None, item["key"]), done)

    def _settle(self, item, generation, saved, error):
        error = policy.check_confirmation(saved, error)
        outcome = policy.classify(error)
        listener = self._waiting.pop(item["key"], None)
        # Lo que dijo el servidor vale aunque la sesión haya cambiado mientras llegaba
        postponed = self._record(item, outcome, error, quiet=listener is None)
        if generation != self._ctx.session.generation:
            self._announce_change()
            self.flush()
            return
        if outcome == policy.SENT or (error and error.status):
            self._mark_online()
        if listener:
            listener(saved, error)
        if error is not None and error.status == FORBIDDEN:
            self._ctx.refresh_profile()
        self._continue(policy.SENT if postponed else outcome, error)

    def _record(self, item, outcome, error, quiet):
        """Deja en el teléfono lo que pasó; True si la muestra se deja atrás en esta vuelta."""
        key = item["key"]
        if outcome == policy.SENT:
            self._failures = 0
            if not self._delete(key):
                # Se reenvía después con la misma clave: el servidor no la duplica
                self._postponed.add(key)
                return True
            self._sent += 1 if quiet else 0
        elif outcome == policy.REJECTED:
            self._rejected += 1 if quiet else 0
            rejected = {**item, "state": REJECTED, "error": error.message, "fields": error.fields,
                        "status": error.status}
            if not self._rewrite(rejected):
                self._postponed.add(key)
        elif outcome == policy.WAIT:
            return self._count_failure(item, error)
        return False

    def _count_failure(self, item, error):
        failures = item.get("failures", 0) + 1 if policy.is_server_failure(error) else 0
        postpone = failures >= policy.FAILURES_BEFORE_POSTPONING
        if failures != item.get("failures", 0):
            self._rewrite({**item, "failures": failures, "error": POSTPONED if postpone else ""})
        if postpone:
            self._postponed.add(item["key"])
        return postpone

    def _mark_online(self):
        """El servidor respondió. Sin reenviar aquí: la vuelta en curso sigue su orden."""
        self._settling = True
        self._ctx.shell.set_online(True)
        self._settling = False

    def _continue(self, outcome, error):
        if outcome in (policy.SENT, policy.REJECTED):
            # El aviso al escuchar puede haber empezado ya el siguiente envío
            if self.sending_key is None and self._ctx.session.is_open:
                self._send_next()
        elif outcome == policy.SESSION:
            if self._ctx.session.is_open:
                self._ctx.report_error(error)
        else:
            self._wait(error)

    def _wait(self, error):
        """Se detiene para conservar el orden y programa el siguiente intento."""
        if isinstance(error, ConnectionFailed) and not isinstance(error, ResponseTimeout):
            self._ctx.shell.set_online(False)
        self._release_listeners(error)
        manual = self._manual
        self._finish()
        if manual:
            self._warn_not_sent(error)
        self._schedule_retry(error)

    def _end_round(self):
        """No queda nada que intentar ahora; lo que se dejó atrás se reintenta más tarde."""
        postponed, manual = bool(self._postponed), self._manual
        self._release_listeners(None)
        self._finish()
        if postponed:
            if manual:
                self._warn_not_sent(None)
            self._schedule_retry(None)

    def _release_listeners(self, error):
        waiting, self._waiting = self._waiting, {}
        for listener in waiting.values():
            listener(None, error or ApiError(POSTPONED))

    def _warn_not_sent(self, error):
        """El aviso de sin conexión solo cuando no hubo respuesta del servidor."""
        offline = isinstance(error, ConnectionFailed)
        kind, message = (notices.OFFLINE, STILL_OFFLINE) if offline else (notices.SERVER, SERVER_NOT_READY)
        self._ctx.notifier.show(notices.Notice(kind, message))

    def _schedule_retry(self, error):
        self._failures += 1
        self._cancel_timer()
        delay = policy.calculate_delay(self._failures, error)
        self._timer = self._schedule(lambda _dt: self.flush(), delay)

    def _finish(self):
        sent, rejected = self._sent, self._rejected
        self._sent = self._rejected = 0
        self._manual = False
        if rejected:
            message = f"Muestras por corregir: {rejected}. Revise Por enviar."
            self._ctx.notifier.show(notices.Notice(notices.RULE, message))
        elif sent:
            self._ctx.notifier.succeed(f"Muestras enviadas: {sent}")
        self._announce_change()
        if sent:
            self._ctx.refresh_lists()

    def _cancel_timer(self):
        if self._timer:
            self._timer.cancel()
        self._timer = None

    def _announce_change(self):
        self._ctx.shell.refresh_queue_status()
