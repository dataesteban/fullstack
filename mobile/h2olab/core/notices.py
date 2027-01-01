"""Tipos y textos de aviso, los mismos de la web (progress/lider_H3b_r0.md)."""

from collections import namedtuple

from .errors import ConnectionFailed

SUCCESS = "success"
VALIDATION = "validation"
RULE = "rule"
SESSION = "session"
SERVER = "server"
OFFLINE = "offline"

SAVED = "Los cambios se guardaron."
DELETED = "Registro eliminado."
CHECK_FIELDS = "Revise los campos marcados."
SESSION_ENDED = "Su sesión terminó. Ingrese de nuevo."
SERVER_PROBLEM = "Tuvimos un problema. Intente de nuevo."

Notice = namedtuple("Notice", "kind message")


def describe_error(error, shown_fields=()):
    """Aviso de un ApiError. shown_fields son los campos que la pantalla ya marca."""
    if isinstance(error, ConnectionFailed):
        return Notice(OFFLINE, error.message)
    status = error.status
    if status == 401:
        return Notice(SESSION, SESSION_ENDED)
    if status in (413, 422) or (status is None and error.fields):
        return Notice(VALIDATION, _describe_validation(error, shown_fields))
    if status is None or status >= 500:
        code = f" Código de soporte: {error.support_id}." if error.support_id else ""
        return Notice(SERVER, SERVER_PROBLEM + code)
    return Notice(RULE, error.message)


def _describe_validation(error, shown_fields):
    if not error.fields:
        return error.message
    hidden = [text for field, text in error.fields.items() if field not in shown_fields]
    return " ".join(hidden) if hidden else CHECK_FIELDS
