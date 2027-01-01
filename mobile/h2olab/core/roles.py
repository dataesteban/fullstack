"""Matriz de roles de la web. Ocultar en pantalla no reemplaza la validación del servidor."""

ADMIN = 0
SECONDARY_ADMIN = 1
STAFF = 2

ROLE_NAMES = {ADMIN: "Administrador", SECONDARY_ADMIN: "Admin. secundario", STAFF: "Administrativo"}


def get_role(user):
    return int(user["Tipo_usuario"])


def is_admin(user):
    """Administradores: crean y eliminan muestras y manejan los módulos."""
    return get_role(user) in (ADMIN, SECONDARY_ADMIN)


def can_manage_account(actor, target):
    """El Admin. secundario no modifica administradores."""
    return is_admin(actor) and (get_role(actor) == ADMIN or get_role(target) != ADMIN)


def can_disable_or_delete(actor, target):
    """Además, nadie deshabilita ni elimina su propia cuenta."""
    return can_manage_account(actor, target) and actor["id"] != target["id"]


def list_assignable_roles(actor):
    lowest = ADMIN if get_role(actor) == ADMIN else SECONDARY_ADMIN
    return [(role, name) for role, name in ROLE_NAMES.items() if role >= lowest]
