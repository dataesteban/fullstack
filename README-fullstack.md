# H2O-LAB (proyecto `fullstack`) — Guía de instalación y estado actual

Repositorio real/completo del proyecto (usar este, no `weizmanfabian/h20-lab`):
```
https://github.com/dataesteban/fullstack.git
```

> ⚠️ El `.env` de este repo trae una contraseña SMTP real en texto plano (`MAIL_PASSWORD`). No subas capturas de pantalla ni compartas el `.env` públicamente.

## Requisitos

- **PHP 7.4.x** (el proyecto usa Laravel 7, requiere PHP `^7.2.5`; con PHP 8 falla)
- **Composer**
- **Node.js** (cualquier versión reciente sirve, pero ver nota de OpenSSL abajo si usas Node 17+)
- **MySQL** (local, usuario `root` sin contraseña, o ajusta `.env`)
- **Git**

En un computador con permisos de administrador, lo más simple es instalar PHP 7.4 + Composer con **XAMPP** o **Laragon**, y MySQL viene incluido ahí también. Node se instala normal desde nodejs.org.

## Instalación desde cero

```bash
git clone https://github.com/dataesteban/fullstack.git
cd fullstack
composer install
npm install
cp .env.example .env   # si no existe .env, si ya existe uno en el repo, úsalo directamente
php artisan key:generate   # solo si APP_KEY está vacío
```

### Base de datos

El repo trae varios `.sql` en la raíz: `h2o-lab.sql`, `h2o-lab0.1.sql`, `h2o-labVA.sql`. **Usa `h2o-lab.sql`** — es el más reciente (confirmado con `git log --oneline -- h2o-lab.sql`).

```sql
CREATE DATABASE `h2o-lab` CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci;
```

Importar (en Linux/Mac o cmd de Windows):
```bash
mysql -u root h2o-lab --default-character-set=utf8mb4 < h2o-lab.sql
```

⚠️ **Si usas PowerShell en Windows**, NO uses `<` para importar ni `Get-Content | mysql` (corrompe tildes/ñ a `??`). Usa en su lugar:
```powershell
cmd /c "mysql -u root h2o-lab --default-character-set=utf8mb4 < h2o-lab.sql"
```

El `.env` debe tener:
```
DB_CONNECTION=mysql
DB_HOST=127.0.0.1
DB_PORT=3306
DB_DATABASE=h2o-lab
DB_USERNAME=root
DB_PASSWORD=
```

### Usuario de prueba

La base trae un usuario real (`Esteban Castañeda Herreño`, `estecasta2000@gmail.com`) pero con contraseña hasheada desconocida. Para poder loguearte, resetea la contraseña:

```bash
php -r "echo password_hash('password123', PASSWORD_BCRYPT);"
```

Copia el hash que te da y corre (reemplaza `<hash>` y el `id` del usuario que quieras):
```sql
UPDATE users SET password='<hash>' WHERE id=31;
```

### Levantar el proyecto

```bash
php artisan serve
```

Por defecto corre en `http://127.0.0.1:8000`. Entra a `/login` con el correo y la contraseña que reseteaste.

## Bugs ya corregidos en este repo (verifica que sigan así)

1. **URLs hardcodeadas a `http://127.0.0.1:8000`** en varios archivos `.blade.php` y en `resources/js/app.js` (botones de editar/eliminar, llamadas AJAX a departamentos/municipios, etc.). Se quitó el prefijo fijo para que use rutas relativas y funcione sin importar el puerto. Si clonas de cero y el problema reaparece, busca y reemplaza:
   ```bash
   grep -rl "127.0.0.1:8000" resources/
   ```
2. **`app/Http/Controllers/muestrasController.php`**, método `update()`: tenía una línea que intentaba guardar `NombreCompleto` directamente en la tabla `muestra`, pero esa columna no existe ahí (pertenece a `usuario_cliente`). Esa línea fue eliminada.
3. **`app/Http/Controllers/usersController.php`**: en el repo `weizmanfabian/h20-lab` (el otro, menos completo) este archivo no existía y causaba un error 500 en `/users`. En `fullstack` ya existe y funciona.

## Notas si usas Node 17 o más reciente

Si al correr `npm run dev` o `npm run watch` sale el error `error:0308010C:digital envelope routines::unsupported`, es porque Webpack viejo (el que usa Laravel Mix en este proyecto) no es compatible con OpenSSL 3 de Node nuevo. Solución:

```bash
export NODE_OPTIONS=--openssl-legacy-provider   # Linux/Mac
$env:NODE_OPTIONS = "--openssl-legacy-provider" # PowerShell
npm run dev
```

## Mapeo de modelos a tablas (por si algo no carga)

| Modelo | Tabla |
|---|---|
| `muestrasModel` | `muestra` |
| `usersModel` | `users` |
| `DepartamentoModel` | `departamentos` |
| `MunicipioModel` | `municipios` |
| `parametroModel` (usar este, no `parametModel`) | `parametros` |
| `resultadoModel` | `resultado` |
| `encargado_muestraModel` | `encargado_muestra` |
| `usuario_clienteModel` | `usuario_cliente` |

Nota: `parametModel` y `parametroModel` son modelos duplicados apuntando a la misma tabla — probablemente un artefacto de merge. No es necesario arreglarlo salvo que cause conflictos.

## Pendientes / cosas a revisar

- `npm audit` reporta ~130 vulnerabilidades (dependencias viejas del proyecto). **No corras `npm audit fix --force`** — puede romper la compatibilidad con Laravel Mix/Webpack de este proyecto.
- Falta probar a fondo los demás módulos del menú (Clientes, Parámetros, Resultado, Encargado de Muestra) por si tienen bugs similares a los ya encontrados.
- Hay un commit local pendiente de revisar/push en el repo viejo (`weizmanfabian/h20-lab`) con un `SETUP.md` — si sigues usando ese repo en paralelo, revisa si quieres subirlo.

## Contexto rápido para retomar con Claude

Este proyecto es para la materia "Calidad del Software". Se trabajó primero en el repo `weizmanfabian/h20-lab` (menos completo, le faltaba `usersController.php` y hubo que recuperar el `.sql` del historial de git), pero luego se descubrió que `dataesteban/fullstack` es la versión real/completa del mismo proyecto y se migró el trabajo ahí. Los bugs de URLs hardcodeadas y el de `NombreCompleto` se encontraron y corrigieron probando el CRUD de "Muestras" módulo por módulo.
