# Código limpio: antes y después

"Antes" es el commit `72408e7` (incluye el cierre de accesos de `9f2fff4`). "Hoy" es la rama `v2.0` al 2026-12-31.
Para ver un archivo anterior: `git show 72408e7:<ruta>`.

## 1. El controlador hacía todo

Antes, `app/Http/Controllers/muestrasController.php`:

```php
public function destroy($id_muestra){
    die(muestrasModel::where("id_muestra", $id_muestra)->delete());
    return "";
}
```

`store` y `update` armaban el arreglo campo por campo, sin validar, y escribían directo en dos tablas.

Hoy:

```php
public function store(SampleRequest $request, SampleService $samples)
{
    $sample = $samples->save(new muestrasModel(), $request->validated());

    return $this->finish('/tomaMuestras', Notice::SAVED);
}
```

La validación vive en `app/Http/Requests/SampleRequest.php` y las reglas en `app/Services/SampleService.php`
(transacción, y no eliminar una muestra con resultados). Web y API usan las mismas dos clases.

## 2. Una regla de permisos frágil y en un solo lado

Antes, en `UsersController.php`, la comparación era de texto:

```php
abort_if($esAdministrador || (string) $tipoSolicitado === "0", 403);
```

Con `Tipo_usuario="00"` un Admin. secundario se ascendía a Administrador. Hoy, en
`app/Services/UserAccountRules.php`, solo se aceptan las formas exactas y la regla es una sola para web y API:

```php
private const ACCEPTED_ROLES = [0, 1, 2, '0', '1', '2'];

public function isAcceptedRole($role): bool
{
    return in_array($role, self::ACCEPTED_ROLES, true);
}
```

## 3. Apps cliente acopladas a la base

| | Antes | Hoy |
|---|---|---|
| Móvil | `mobile/db.py` con usuario y clave de MySQL dentro del APK, y `mobile/main.py` de 710 líneas | `h2olab/` en capas: `core` (API, sin Kivy), `offline`, `ui`, `device` |
| Escritorio | SQL y bcrypt propios; mostraba `str(exc)` al usuario | `labdesk/` usa `h2olab.core`; no lo copia |
| Errores | Texto crudo de MySQL | Un formato en la API y textos fijos por tipo en las tres apps |
| Reglas de IRCA | No existía; el veredicto se digitaba | Una sola implementación: `app/Irca/` |

## 4. Criterios revisados

| Criterio | Estado |
|---|---|
| Nombres | Identificadores nuevos en inglés y comentarios en español. Tablas, columnas y clases heredadas conservan su nombre |
| Funciones pequeñas y responsabilidad única | Controladores delgados; reglas en `Services`, cálculo en `Irca`, presentación en `Presenters` |
| Sin duplicidad | Web y API comparten FormRequest y servicios; móvil y escritorio comparten `core` |
| Errores | `app/Exceptions/` arma el formato único; el detalle técnico va al log con un código de soporte |
| Código muerto | Se borraron controladores sin rutas, vistas sin uso y archivos sobrantes de `public/` |

## 5. Deuda que queda

- Nombres heredados sin convención (`muestrasController`, `usuario_clienteModel`).
- Modelos repetidos: `parametModel.php` no se usa y repite `parametroModel`; `resultModel` y `resultadoModel`
  apuntan a lo mismo; `usersModel` convive con `User`.
- Dos clases no cumplen PSR-4 por mayúsculas (`usersController`, `usersModel`).
- `mobile/h2olab/ui/screens/sample_form.py` es el módulo más grande (unas 600 líneas).
- No se ha corrido un analizador estático (SonarQube, PHPStan o Pylint): la revisión fue por lectura y pruebas.
  [PENDIENTE: medida] complejidad ciclomática.
