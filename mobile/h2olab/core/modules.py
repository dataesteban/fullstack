"""Módulos administrativos: campos y reglas, según app/Http/Requests."""

from collections import namedtuple

from . import roles

Field = namedtuple("Field", "name label kind required options", defaults=("text", False, ()))
Module = namedtuple("Module", "path title singular icon id_key title_key detail_keys fields")

GENDERS = (("M", "Masculino"), ("F", "Femenino"))
MEASUREMENT_KEYS = ("conductividad", "cloro", "turbiedad", "color", "coliformes", "ecoli", "ph")
LOCKED_PARAMETER_FIELDS = ("nom_bd", "puntaje_irca")

CLIENTS = Module(
    "clientes", "Clientes", "cliente", "account-group-outline", "idCliente", "NombreCompleto",
    ("documento", "Correo", "Telefono"),
    (
        Field("documento", "Documento", "integer", True),
        Field("NombreCompleto", "Nombre completo", required=True),
        Field("Genero", "Género", "choice", options=GENDERS),
        Field("Correo", "Correo", "email"),
        Field("Telefono", "Teléfono", "integer"),
    ),
)
SUPERVISORS = Module(
    "encargados", "Encargados de muestra", "encargado", "account-hard-hat", "id_encargado", "Nombre_completo",
    ("Cargo", "Correo", "Telefono"),
    (
        Field("Nombre_completo", "Nombre completo", required=True),
        Field("Cargo", "Cargo", "choice", True, (("aprendiz", "Aprendiz"), ("instructor", "Instructor"))),
        Field("Genero", "Género", "choice", True, GENDERS),
        Field("Correo", "Correo", "email", True),
        Field("Telefono", "Teléfono", "integer", True),
    ),
)
PARAMETERS = Module(
    "parametros", "Parámetros", "parámetro", "tune-variant", "id_parametro", "Nom_parametro",
    ("Unidad_medida", "minimo", "maximo"),
    (
        Field("Nom_parametro", "Nombre", required=True),
        Field("Unidad_medida", "Unidad de medida", required=True),
        Field("metodo", "Método", required=True),
        Field("minimo", "Mínimo", "decimal", True),
        Field("maximo", "Máximo", "decimal", True),
        Field("nom_bd", "Columna del resultado", "choice", options=tuple((key, key) for key in MEASUREMENT_KEYS)),
        Field("puntaje_irca", "Puntaje IRCA", "decimal"),
    ),
)
USERS = Module(
    "usuarios", "Usuarios", "usuario", "account-key-outline", "id", "name", ("email",),
    (
        Field("name", "Nombre", required=True),
        Field("email", "Correo", "email", True),
        Field("password", "Contraseña (8 caracteres o más)", "password"),
        Field("Tipo_usuario", "Rol", "choice", True),
    ),
)
MODULES = {module.path: module for module in (CLIENTS, USERS, PARAMETERS, SUPERVISORS)}


def list_form_fields(module, actor, record=None):
    """Campos del formulario ajustados al registro y a quien lo edita."""
    fields = list(module.fields)
    if module is USERS:
        roles_allowed = tuple(roles.list_assignable_roles(actor))
        fields = [field._replace(options=roles_allowed) if field.name == "Tipo_usuario"
                  else field._replace(required=record is None) if field.name == "password"
                  else field for field in fields]
    return fields


def is_protected_parameter(module, record):
    """Los parámetros de la Resolución 2115 no se eliminan ni cambian de puntaje o columna."""
    return module is PARAMETERS and record is not None and record.get("puntaje_irca") not in (None, "")


def build_payload(fields, values):
    """Registro completo, como lo pide la API; una contraseña vacía no se envía."""
    payload = {}
    for field in fields:
        value = values.get(field.name)
        value = "" if value is None else value
        if field.kind == "password":
            if value:
                payload[field.name] = value
            continue
        payload[field.name] = value.strip() if isinstance(value, str) else value
    return payload


def find_missing(fields, values):
    return {
        field.name: f"Complete el campo {field.label.split(' (')[0].lower()}."
        for field in fields
        if field.required and str(values.get(field.name, "") if values.get(field.name) is not None else "").strip() == ""
    }


def describe_record(module, record):
    details = [str(record[key]) for key in module.detail_keys if record.get(key) not in (None, "")]
    if module is USERS:
        details.append(roles.ROLE_NAMES.get(int(record["Tipo_usuario"]), ""))
    return ", ".join(details)
