"""Qué hacer con una muestra según la respuesta, y cuándo volver a intentar."""

import random

from ..core.errors import ApiError, ConnectionFailed

SENT = "sent"
REJECTED = "rejected"
SESSION = "session"
WAIT = "wait"
# Respuestas que no cambian por repetir: la persona debe decidir
_REJECTIONS = (400, 403, 409, 413, 422)
_FIRST_WINDOW_SECONDS = 10
_OFFLINE_CEILING_SECONDS = 30
_SERVER_CEILING_SECONDS = 300


UNCONFIRMED = "El servidor respondió sin confirmar la muestra."
# Tras estos fallos del servidor seguidos, la muestra deja pasar a las demás
FAILURES_BEFORE_POSTPONING = 3


def check_confirmation(saved, error):
    """Solo un id_muestra válido confirma: una respuesta vacía o ajena no autoriza a borrar nada."""
    if error is not None:
        return error
    identifier = saved.get("id_muestra") if isinstance(saved, dict) else None
    return None if str(identifier).isdigit() and int(identifier) > 0 else ApiError(UNCONFIRMED)


def is_server_failure(error):
    return error is not None and error.status is not None and error.status >= 500


def classify(error):
    """Ante la duda se conserva y se reintenta: la clave de envío evita duplicar."""
    if error is None:
        return SENT
    if error.status == 401:
        return SESSION
    return REJECTED if error.status in _REJECTIONS else WAIT


def calculate_delay(failures, error, pick=random.uniform):
    """Espera exponencial con azar. Sin conexión el techo es bajo para notar pronto que volvió."""
    ceiling = _OFFLINE_CEILING_SECONDS if isinstance(error, ConnectionFailed) else _SERVER_CEILING_SECONDS
    window = min(_FIRST_WINDOW_SECONDS * 2 ** (min(failures, 10) - 1), ceiling)
    return pick(window / 2, window)
