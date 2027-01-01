# H2O-LAB

Sistema de un laboratorio de calidad del agua: registra muestras y resultados, calcula el índice de riesgo IRCA
(Resolución 2115 de 2007), genera el informe en PDF y lo envía al cliente por correo. Proyecto académico de Calidad
del Software.

| Aplicación | Carpeta | Tecnología | Se conecta a |
|---|---|---|---|
| Web y API | raíz | Laravel 7, PHP 7.4, Vue | MySQL 8 |
| Escritorio (Windows) | `desktop/` | Python, customtkinter | la API |
| Móvil (Android) | `mobile/` | Python, KivyMD | la API |

Solo el servidor web conoce las credenciales de la base. Todo se ha probado en Windows 11; en Linux no.

## Requisitos

| Para | Se necesita |
|---|---|
| Web y API | PHP 7.4 (no funciona con PHP 8) con `pdo_mysql`, `mbstring`, `openssl`, `dom`, `fileinfo` y `zip`; Composer 2; MySQL 8 |
| Recompilar el front (opcional) | Node 18 |
| Escritorio | Python 3.14 |
| Móvil en el PC | Python 3.11 |
| APK | Linux o Docker con Buildozer |

## Instalación desde una base vacía

Los comandos son para PowerShell, desde la carpeta del proyecto.

**1. Dependencias y configuración**

```powershell
composer install
Copy-Item .env.example .env   # solo si no existe .env
php artisan key:generate
```

Composer advierte que dos clases no cumplen PSR-4; en Windows no afecta.

En `.env`:

| Variable | Valor |
|---|---|
| `APP_DEBUG` | `false` |
| `DB_DATABASE` | `h2o-lab` |
| `DB_USERNAME`, `DB_PASSWORD` | los de su MySQL |
| `MAIL_MAILER` | `smtp` para enviar; `log` para probar sin enviar (queda en `storage/logs`) |
| `MAIL_HOST`, `MAIL_PORT`, `MAIL_USERNAME`, `MAIL_PASSWORD`, `MAIL_ENCRYPTION` | los de su servidor SMTP |
| `MAIL_FROM_ADDRESS`, `MAIL_FROM_NAME` | remitente; sin dirección no se puede enviar |
| `API_TOKEN_HOURS` | opcional, horas de sesión de la API (24) |

El `.env` no debe publicarse.

**2. Base de datos**

```powershell
mysql -u root -p -e 'CREATE DATABASE `h2o-lab` CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci'
mysql -u root -p --default-character-set=utf8mb4 h2o-lab -e "source database/schema.sql"
php artisan migrate
```

`database/schema.sql` trae la estructura, departamentos, municipios y parámetros, sin usuarios ni datos. No use los
archivos `h2o-lab*.sql` de la raíz: son copias antiguas.

**3. Primer administrador**

Abra `php artisan tinker` y pegue, cambiando nombre, correo y clave (mínimo 8 caracteres):

```php
(new App\User)->forceFill(['name' => 'Administrador', 'email' => 'admin@example.com', 'password' => bcrypt('CambieEstaClave'), 'Tipo_usuario' => 0, 'estado' => 0])->save();
```

Salga con `exit`. Los demás usuarios se crean desde la web.

## Ejecución

### Web y API

```powershell
php artisan serve
```

Abra `http://127.0.0.1:8000`. Los archivos de `public/` ya están compilados. Para recompilarlos:

```powershell
npm install
$env:NODE_OPTIONS = "--openssl-legacy-provider"
npm run prod
```

### Escritorio

```powershell
pip install customtkinter pillow
python desktop/app.py
```

La dirección del servidor se cambia con el botón de ajustes del ingreso, o copiando
`desktop/config.example.ini` como `config.ini`. Para generar el ejecutable:

```powershell
pip install pyinstaller
cd desktop
python -m PyInstaller --noconfirm H2OLab.spec   # queda en desktop/dist/H2OLab.exe
```

### Móvil

En el PC:

```powershell
pip install "kivy[base]==2.2.1" kivymd==1.1.1 plyer pillow   # con Python 3.11
python mobile/main.py
```

APK, desde `mobile/` en Linux o en un contenedor de Buildozer:

```bash
buildozer android debug   # bin/h2olab-2.0-arm64-v8a-debug.apk
```

[PENDIENTE: medida] Compilar e instalar el APK final y registrar tamaño y tiempo de arranque.

En el ingreso, **Ajustes del servidor** define la dirección:

| Dónde corre la app | Servidor | Dirección en la app |
|---|---|---|
| Emulador o teléfono por USB | `php artisan serve` y `adb reverse tcp:8000 tcp:8000` | `http://127.0.0.1:8000` |
| Teléfono en la misma red | `php artisan serve --host=0.0.0.0` y abrir el puerto en el firewall | `http://IP-del-PC:8000` |

La conexión es HTTP sin cifrar: use solo una red de confianza. Detalles del modo sin conexión en
[`mobile/README.md`](mobile/README.md).

#### Conectar un teléfono por Wi-Fi

1. Teléfono y PC en la misma red. La IP del PC sale con `ipconfig` (adaptador Wi-Fi); puede cambiar de un día a otro.
2. En la carpeta del proyecto: `php artisan serve --host=0.0.0.0`.
3. Permitir el puerto en el firewall, en PowerShell **como administrador** (una sola vez):

   ```powershell
   New-NetFirewallRule -DisplayName "H2O-LAB prueba movil" -Direction Inbound -Protocol TCP -LocalPort 8000 -RemoteAddress LocalSubnet -Action Allow -Profile Any
   ```

4. Abrir `http://IP-del-PC:8000` en el navegador del teléfono. Si sale el ingreso, la red está bien.
5. Escribir esa misma dirección en **Ajustes del servidor** y tocar **Probar conexión**.

| Si no conecta | Qué revisar |
|---|---|
| El servidor arranca, pero el teléfono no llega | El firewall: Windows bloquea las conexiones entrantes si la red es pública (paso 3) |
| Se escribió `0.0.0.0` o `127.0.0.1` en el teléfono | Usar la IP del PC; esas direcciones apuntan al propio teléfono |
| Antes funcionaba | La IP del PC cambió: volver a mirarla con `ipconfig` |
| Nada de lo anterior | Datos móviles encendidos, red de invitados o un módem que aísla los equipos: conectar por USB con `adb reverse` |

Usarlo solo en una red de confianza: el servidor queda visible para los equipos de esa red y el tráfico va sin cifrar. Al terminar:
`Remove-NetFirewallRule -DisplayName "H2O-LAB prueba movil"` (como administrador).

## Pruebas

```powershell
php vendor/bin/phpunit                                   # web y API
node --test tests/js                                     # reglas del front
cd desktop; python -B -m unittest discover -s tests      # escritorio
cd ../mobile; python -B -m unittest discover -s tests    # móvil
```

Las pruebas PHP usan la base `h2o-lab-test` con las credenciales del `.env`: **la borran y la crean en cada corrida**.
Las de escritorio y móvil abren ventanas: necesitan una sesión de escritorio abierta.

## Límites conocidos

- El móvil envía las muestras pendientes solo con la app abierta; no hay servicio en segundo plano.
- `H2OLab.exe` no está firmado: Windows SmartScreen puede advertir al abrirlo.
- No hay HTTPS y `php artisan serve` es un servidor de desarrollo: no está listo para publicarse en internet.
- PHP 7.4 y Laravel 7 ya no tienen soporte y hay dependencias con vulnerabilidades conocidas
  ([detalle](docs/calidad/normas-iso.md)).
- En Linux no se ha probado: las clases `usersController` y `usersModel` están en archivos con otras mayúsculas y
  probablemente no carguen.
- No hay recuperación de clave por correo: la cambia un administrador.

## Documentación

| Documento | Contenido |
|---|---|
| [API](docs/api.md) | Rutas, roles, errores |
| [Diagramas UML](docs/diagramas-uml.md) | Casos de uso, componentes, datos, clases y secuencias |
| [Proceso](docs/calidad/proceso.md) | Avance por hitos y rondas de revisión |
| [Pruebas](docs/calidad/pruebas.md) | Estrategia, cantidades, fallas corregidas y capturas |
| [Código limpio](docs/calidad/codigo-limpio.md) | Antes y después |
| [Normas ISO](docs/calidad/normas-iso.md) | 9001, 27001, 25010 y 29119: qué se cumple y qué no |
| [Diseño](docs/diseno/sistema.md) | Paleta, tipografía y componentes |

**Última actualización:** 2026-12-31
