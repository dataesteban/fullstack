"""Conversión entre el formulario de muestra y lo que queda guardado."""

from datetime import datetime

from ..core.samples import COORDINATE_FIELDS, STEP_CONFIRM, SampleDraft, find_step
from .store import PENDING


def build_item(draft, payload, server, user_id, previous=None, now=None):
    """previous es la muestra guardada que se reemplaza: conserva su archivo, su hora de captura y su puesto."""
    captured_at = previous["captured_at"] if previous else (now or datetime.now()).isoformat(timespec="seconds")
    return {
        "file": previous.get("file", previous["key"]) if previous else draft.send_key,
        "key": draft.send_key, "server": server, "user_id": user_id, "payload": payload,
        "form": {"data": draft.data, "client_name": draft.client_name,
                 "checked_document": draft.checked_document},
        "captured_at": captured_at, "state": PENDING, "error": "", "fields": {}, "status": None,
    }


def restore_draft(item):
    """Borrador para corregir una muestra guardada, en el paso del primer campo con error."""
    form = item["form"]
    draft = SampleDraft(dict(form["data"]), client_name=form["client_name"])
    draft.checked_document = form["checked_document"]
    draft.send_key = item["key"]
    draft.step = min((find_step(name) for name in item["fields"]), default=STEP_CONFIRM)
    open_rejected_location(draft, item["fields"])
    return draft


def open_rejected_location(draft, fields):
    """Una coordenada rechazada se muestra como campo editable, con su motivo."""
    if any(name in fields for name in COORDINATE_FIELDS):
        draft.gps_manual = True
        draft.gps_message = "Revise la ubicación."
