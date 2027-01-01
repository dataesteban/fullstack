# API de H2O-LAB

Base: `/api`. Entrada y salida en JSON. Con excepción del inicio de sesión, toda ruta exige
`Authorization: Bearer <token>`.

## Preparar la base

```bash
php artisan migrate                    # sobre una base existente (haga copia antes)
# base nueva: cargar database/schema.sql y luego ejecutar php artisan migrate
```

Las pruebas usan la base `h2o-lab-test` con las credenciales del `.env`. Al empezar la borran y la crean de
nuevo; al terminar queda creada (se puede eliminar sin consecuencias). Nunca tocan `h2o-lab`.

## Convenciones

- Roles: `0` Administrador, `1` Admin. secundario, `2` Administrativo. En las tablas, "Admin" = roles 0 y 1;
  "Todos" = cualquier usuario con sesión.
- Éxito: `{"data": ...}`. Creación: 201. Eliminación y cierre de sesión: 204 sin cuerpo.
- Error: un único formato, descrito en "Errores".
- Los listados aceptan `?buscar=texto`.

| Código | Cuándo |
|---|---|
| 401 | Sin token, token vencido o revocado, usuario deshabilitado, o credenciales erradas al entrar |
| 403 | El rol no permite la acción; usuario deshabilitado al entrar |
| 404 | El registro o la ruta no existen |
| 405 | Método no permitido en la ruta |
| 409 | Los datos actuales impiden la operación: registros asociados, o un parámetro mal configurado |
| 413 | Solicitud demasiado grande |
| 422 | Datos inválidos; ningún campo admite listas, objetos ni emojis (las contraseñas sí admiten emojis) |
| 429 | Demasiados intentos (por minuto: 120 en la vista previa y 60 en el resto, por usuario; sin token válido, por IP. Ingresos fallidos, ver "Sesión") |
| 500 | Error interno (sin detalles técnicos) |
| 503 | Servicio en mantenimiento |

## Errores

```json
{
  "estado": 422,
  "codigo": "VALIDACION",
  "mensaje": "Revise los datos enviados.",
  "ruta": "POST /api/muestras",
  "ubicacion": "body",
  "errores": {"NombreCompleto": "Este cliente es nuevo: escriba su nombre."},
  "idError": "a3f9c2"
}
```

- `errores`: un solo mensaje por campo. La clave es el nombre que envió el cliente.
- `ubicacion`: `header`, `path`, `query` o `body`. Se validan en ese orden y se responde en la primera que
  falle. `header`: un cuerpo que no es JSON ni formulario. `path`: un identificador que no es un entero positivo.
- Sin campos que señalar (401, 403, 404, 409, 500...) no van `ubicacion` ni `errores`.
- Un cuerpo que no es un JSON válido responde 422 con `ubicacion: body`, "El cuerpo no es un JSON válido" y sin `errores`.
- `codigo`: `VALIDACION` (422, 413), `NO_AUTENTICADO`, `SIN_PERMISO`, `NO_ENCONTRADO`, `METODO_NO_PERMITIDO`,
  `CONFLICTO`, `DEMASIADOS_INTENTOS`, `ERROR_INTERNO`, `NO_DISPONIBLE`.
- `idError`: identifica el error en `storage/logs`, donde queda el detalle técnico sin contraseñas ni tokens.

## Sesión

| Método y ruta | Rol | Entrada | Salida | Errores |
|---|---|---|---|---|
| `POST /sesion` | Público | `email`, `password` | `token`, `vence`, `usuario{id,name,email,Tipo_usuario}` | 401, 403, 422, 429 |
| `DELETE /sesion` | Todos | — | 204 | 401 |
| `GET /perfil` | Todos | — | `id`, `name`, `email`, `Tipo_usuario` | 401 |

Ingresos fallidos, por minuto, con el mismo cupo en la web: 5 por cuenta (el correo con o sin tildes o mayúsculas
es la misma) y 20 por IP. Al pasarlos responde 429, exista o no el correo. Un ingreso correcto reinicia el de la cuenta.

Límites conocidos:
- El cupo de la cuenta no depende de la IP: quien conozca un correo puede dejarlo sin ingresar por un minuto, y
  repetirlo.
- El contador vive en el caché de archivos, que no suma de forma atómica: con un servidor que atienda varias
  peticiones a la vez, una ráfaga puede evaluar algunas claves más de las 5.

`DELETE /sesion` no cuenta para el cupo ni se bloquea por él.

El token vence a las 24 horas (`API_TOKEN_HOURS`). Se revoca al cerrar sesión, al deshabilitar el usuario
o al cambiarle la contraseña por la API. En la base solo queda su hash.

## Muestras

| Método y ruta | Rol | Salida | Errores |
|---|---|---|---|
| `GET /muestras` | Todos | Lista con `DepNombre`, `CiuNombre`, `NombreCompleto`. Busca por documento, consecutivo, punto o cliente | |
| `GET /muestras/{id}` | Todos | Una muestra | 404 |
| `POST /muestras` | Admin | Muestra creada | 422 |
| `PUT /muestras/{id}` | Todos | Muestra actualizada | 404, 422 |
| `DELETE /muestras/{id}` | Admin | 204 | 404, 409 |

### Clave de envío

`POST /muestras` admite el encabezado opcional `X-Clave-Envio` (un UUID) para reintentar sin duplicar. El cliente
genera una clave por formulario y la repite en cada reintento. Sin el encabezado, cada solicitud crea una muestra.

| Caso | Respuesta |
|---|---|
| Clave nueva | 201 con la muestra creada |
| Misma clave, mismo usuario y mismos datos (también a la vez) | 200 con la muestra ya creada |
| Misma clave con datos distintos | 409 `CONFLICTO` |
| La muestra de esa clave ya se eliminó | 409 `CONFLICTO` |
| Clave que no es un UUID | 422, `ubicacion: header` |

La clave es propia de cada usuario.

Entrada de `POST` y `PUT` (se envía la muestra completa):

| Campo | Regla |
|---|---|
| `documento` | Entero positivo. Obligatorio |
| `NombreCompleto` | Máx. 70. Obligatorio si el documento no es de un cliente registrado; solo sirve para crear ese cliente. Con un cliente ya registrado se ignora: su nombre se cambia en `/clientes` |
| `fecha_rrecepcion`, `fecha_muestreo` | `AAAA-MM-DD`. Obligatorias |
| `hora_rrecepcion`, `hora_muestreo` | `HH:MM` o `HH:MM:SS`. Obligatorias |
| `punto_muestreo`, `direccion` | Máx. 100. Obligatorios |
| `tipo_muestra` | `Compuesta`, `Simple` o `Integrada` |
| `latitud`, `longitud`, `altitud` | Números: -90 a 90, -180 a 180, -500 a 9000. Obligatorios, con punto decimal, máx. 20 caracteres |
| `id_departamento`, `id_municipio` | El municipio debe ser del departamento |
| `Observaciones` | Máx. 300. Opcional |
| `Caudal`, `Temperatura`, `PH`, `Conductividad`, `Volumen`, `Tiempo` | Texto, máx. 100. Opcionales |

## Resultados

| Método y ruta | Rol | Entrada | Salida | Errores |
|---|---|---|---|---|
| `GET /resultados` | Todos | `buscar` (documento, muestra, punto, cliente) | Lista | |
| `GET /resultados/{id}` | Todos | — | Resultado con `alertas` | 404 |
| `POST /resultados` | Todos | `id_muestra`, `fecha_resultado`, valores | Resultado con `alertas` | 409, 422 |
| `PUT /resultados/{id}` | Todos | `fecha_resultado`, valores | Resultado con `alertas` | 404, 409, 422 |
| `DELETE /resultados/{id}` | Todos | — | 204 | 404 |
| `GET /resultados/parametros` | Todos | — | Parámetros que se miden, con límites | |
| `GET /resultados/excel` | Todos | — | Archivo `Resultados.xlsx` | |
| `GET /resultados/{id}/informe` | Todos | — | Informe PDF, el mismo de la web: `resultado-<id>-<AAAAMMDD>-<HHMM>.pdf` | 401, 404, 422 |
| `POST /resultados/vista-previa` | Todos | valores (solo los escritos) | IRCA sin guardar y estado de cada valor | 401, 409, 422, 429 |

Valores: `conductividad`, `cloro`, `turbiedad`, `color`, `coliformes`, `ecoli`, `ph`. Números no negativos,
con punto o coma decimal (máx. 4 decimales). Al menos uno con puntaje IRCA. En `PUT`, un valor omitido se
conserva y uno enviado vacío se borra.

El servidor pone `idCliente`, `id_encargado` (el usuario de la sesión), `irca`, `nivel_riesgo` y `resultado`
(`APTO` / `NO APTO`); lo que envíe el cliente para esos campos se ignora. La muestra debe tener un cliente
registrado con su documento. Los resultados anteriores a esta versión salen como `"sin calcular"` e `irca: null`.

### Vista previa

Calcula sin guardar, para mostrar el IRCA mientras se digita. Tiene un cupo propio de 120 solicitudes por minuto y por usuario.

```json
{"data": {
  "irca": 25.3, "nivel_riesgo": "medio", "resultado": "NO APTO",
  "alertas": ["Conductividad (in situ) fuera del límite aceptable."],
  "parametros": {
    "cloro": {"estado": "cumple", "mensaje": null},
    "turbiedad": {"estado": "no_cumple", "mensaje": null},
    "color": {"estado": "invalido", "mensaje": "Escriba un número mayor o igual a 0"}
  }
}}
```

- `estado`: `cumple`, `no_cumple` o `invalido`. Las claves no enviadas o vacías no aparecen.
- Con algún valor `invalido`, `irca`, `nivel_riesgo` y `resultado` van en `null` y `alertas` vacía.
- Sin ningún parámetro con puntaje, `irca`, `nivel_riesgo` y `resultado` van en `null`.
- 409: un parámetro está mal configurado o falta, con el mismo mensaje que al guardar.

### IRCA

Puntajes de lo que incumple / puntajes de lo analizado × 100, redondeado a un decimal. Los límites son
inclusivos y salen de la tabla `parametros`. Niveles: 0–5 sin riesgo; 5,1–14 bajo; 14,1–35 medio;
35,1–80 alto; 80,1–100 inviable sanitariamente. La conductividad no puntúa: fuera de límite genera una alerta.

Si un parámetro tiene un límite o puntaje inválido (no numérico, vacío o mínimo mayor que máximo) no se
calcula nada: guardar un resultado responde 409 hasta que se corrija el parámetro. Lo mismo ocurre si el
resultado trae un valor de un parámetro que ya no existe en la tabla.

## Clientes, encargados y parámetros (Admin)

`{modulo}` es `clientes`, `encargados` o `parametros`.

| Método y ruta | Salida | Errores |
|---|---|---|
| `GET /{modulo}` y `GET /{modulo}/{id}` | Lista / registro | 404 |
| `POST /{modulo}` | Registro creado | 422 |
| `PUT /{modulo}/{id}` | Registro actualizado (se envía completo) | 404, 422 |
| `DELETE /{modulo}/{id}` | 204 | 404, 409 |

Un cliente con muestras o resultados no se puede eliminar (409). Al cambiar su documento, sus muestras pasan al
nuevo número.

Los parámetros con `puntaje_irca` son los de la Resolución 2115: no se eliminan (409) ni cambian de `nom_bd`
o `puntaje_irca` (422; reenviar el mismo valor sí se admite). Nombre, unidad, método y límites se editan.

| Módulo | Campos (`*` obligatorio) | Busca por |
|---|---|---|
| clientes | `documento*` (único), `NombreCompleto*`, `Genero` (M/F), `Correo`, `Telefono` | documento, nombre, correo |
| encargados | `Nombre_completo*`, `Cargo*` (aprendiz/instructor), `Genero*`, `Correo*`, `Telefono*` | nombre, correo |
| parametros | `Nom_parametro*`, `Unidad_medida*`, `metodo*`, `minimo*`, `maximo*` (≥ mínimo), `nom_bd` (único), `puntaje_irca` (0–100) | nombre, nom_bd, unidad |

`GET /clientes/documento/{documento}` está disponible para todos los roles y devuelve `documento` y `NombreCompleto`.

## Usuarios (Admin)

| Método y ruta | Entrada | Salida | Errores |
|---|---|---|---|
| `GET /usuarios` | `buscar` (nombre, correo) | Lista sin contraseñas | |
| `GET /usuarios/{id}` | — | Usuario | 404 |
| `POST /usuarios` | `name`, `email` (único), `password` (8–72), `Tipo_usuario` | Usuario | 403, 422 |
| `PUT /usuarios/{id}` | `name`, `email`, `Tipo_usuario`, `password` opcional | Usuario | 403, 404, 422 |
| `PATCH /usuarios/{id}/estado` | `estado`: 0 activo, 1 deshabilitado | Usuario | 403, 404, 422 |
| `DELETE /usuarios/{id}` | — | 204 | 403, 404, 409 |

Un usuario que firmó resultados no se puede eliminar (409): se deshabilita.
`Tipo_usuario` solo admite exactamente `0`, `1` o `2`.

El Admin. secundario no puede crear, ascender, editar, deshabilitar ni eliminar administradores (403).
Nadie puede deshabilitar ni eliminar su propia cuenta.

## Departamentos y municipios (Todos, solo lectura)

| Método y ruta | Salida |
|---|---|
| `GET /departamentos` | `id_departamento`, `DepNombre` |
| `GET /departamentos/{id}/municipios` | `id_municipio`, `CiuNombre`, `id_departamento` |
