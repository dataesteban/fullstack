# Sistema de diseño de H2O-LAB

Prototipos: `web.html` y `movil.html`. Se abren con doble clic, sin servidor y sin internet. Comparten
`estilos.css` (tokens y componentes), `comun.js` (datos inventados, IRCA y piezas), `iconos.css` y `fuentes/`.

Para revisar: `?tema=oscuro` abre en tema oscuro, `?rol=0|1|2` elige el rol y `?red=no` (móvil) simula que no
hay conexión. El rol y la conexión también se cambian en pantalla (barra de estado en la web; panel lateral o
"Más" en el móvil). Esos controles no hacen parte de la aplicación.

## Idea

Un laboratorio de aguas con la disposición que ya usa el escritorio: barra superior azul, menú lateral con
iconos de línea, tablas limpias y barra de estado. No se usa el logo ni la marca de ningún producto ajeno.
Lo propio de H2O-LAB son dos gráficos:

- **Regla IRCA:** cinco tramos con el ancho real de cada nivel (0, 5, 14, 35, 80, 100) y una marca en el valor.
- **Escala del parámetro:** la franja aceptable y la marca de lo medido; la marca cambia de color si no cumple.

Todo lo demás se mantiene sobrio.

## Color

| Token | Claro | Oscuro | Uso |
|---|---|---|---|
| `bg` | `#f3f5f8` | `#11161c` | Fondo |
| `surface` | `#ffffff` | `#1a2229` | Paneles, tablas, campos |
| `surface-2` | `#eaeef4` | `#232d36` | Encima, solo lectura, "Pendiente" |
| `border` | `#d3dae4` | `#2f3a45` | Separadores |
| `field-border` | `#7d8999` | `#6c7b8a` | Borde de campos y botones (3:1) |
| `text` / `muted` | `#111a24` / `#4d5a69` | `#e6e9ec` / `#9aa9b8` | Texto |
| `side` / `selected` | `#fafbfc` / `#dbe9fc` | `#0b0f13` / `#132a4a` | Menú y elemento activo |
| `topbar` / `topfield` | `#002374` / `#1a3c8c` | igual | Barra superior |
| `accent` (texto, foco) | `#0a5fd1` | `#66adff` | Enlaces e icono activo |
| `accent-fill` (con blanco) | `#0a5fd1` | `#0a66d6` | Botón principal |
| `danger` | `#b3221d` | `#ff8a84` | Eliminar y errores |

El escritorio usa hoy `#1d7ef5` en botones con texto blanco, que no llega a 4,5:1. En H5 pasa a `accent-fill`.

### Niveles de riesgo

Siempre color, icono y texto.

| Nivel | IRCA | Icono (MDI) | Claro (texto / fondo) | Oscuro (texto / fondo) |
|---|---|---|---|---|
| Sin riesgo | 0 a 5 | `check-circle-outline` | `#0d6248` / `#daf2e8` | `#52d8aa` / `#10342a` |
| Bajo | 5,1 a 14 | `information-outline` | `#575b00` / `#eff0c4` | `#d5d862` / `#2e3012` |
| Medio | 14,1 a 35 | `alert-outline` | `#854500` / `#fde8c8` | `#f7b058` / `#3b2811` |
| Alto | 35,1 a 80 | `alert-octagon-outline` | `#a81f1a` / `#fde0de` | `#ff918b` / `#401b1c` |
| Inviable sanitariamente | 80,1 a 100 | `cancel` | `#741d66` / `#f4dcef` | `#ec93dc` / `#3b1b35` |
| Pendiente | sin resultado | `clock-outline` | `muted` / `surface-2` | `muted` / `surface-2` |

Solo "Sin riesgo" es "Apta para consumo".

## Tipografía

Roboto (Light, Regular, Medium, Bold), la misma que ya trae KivyMD; por eso no se agrega ninguna dependencia.
Cifras de ancho fijo para que los valores queden alineados.

| Uso | Tamaño y peso |
|---|---|
| Lectura del IRCA | 56 px Light (36 px en la barra móvil) |
| Cifras del tablero | 44 px Light web, 34 px móvil |
| Título de pantalla | 22 px Medium (20 px en la barra móvil) |
| Veredicto | 18 px Bold |
| Encabezado de panel | 16 px Medium |
| Cuerpo y botones | 14 px; campos móviles 16 px |
| Ayudas y encabezados de tabla | 12 a 13 px |

## Espaciado y forma

Múltiplos de 4: 4, 8, 12, 16, 20, 24. Radio de 4 px (etiquetas), 6 px (botones y campos) y 8 px (paneles).
Sin sombras, salvo menú desplegado, avisos y la barra de IRCA fija. Botones y campos: 36 a 38 px en web,
48 a 52 px en móvil. Barra superior 56 px, menú lateral 212 px, barra de estado 32 px.

## Componentes y equivalentes

| Componente | Web (Bootstrap y Vue) | Móvil (KivyMD 1.1.1) | Escritorio (customtkinter) |
|---|---|---|---|
| Barra superior | `navbar` | `MDTopAppBar` | `CTkFrame` (ya existe) |
| Menú | `nav` lateral | `MDBottomNavigation` | Barra lateral `CTkFrame` (ya existe) |
| Iconos | fuente MDI | `MDIcon` (la misma fuente) | `CTkLabel` con la fuente MDI cargada con `FontManager.load_font` |
| Botón principal, normal, peligro | `btn` con los tokens | `MDRaisedButton`, `MDRectangleFlatButton` | `CTkButton` |
| Campo | `form-control` | `MDTextField` (`mode="rectangle"`) | `CTkEntry` |
| Lista de opciones | `select` | `MDDropdownMenu` | `CTkOptionMenu` |
| Fecha y hora | `input date/time` | `MDDatePicker`, `MDTimePicker` | `CTkEntry` validado |
| Tabla / lista | `table` (fichas bajo 720 px) | `MDList` con filas propias | `CTkScrollableFrame` con filas |
| Filtros de estado | grupo de botones | `MDChip` | `CTkSegmentedButton` |
| Etiqueta de nivel | `span` propio | `MDBoxLayout` + `MDIcon` + `MDLabel` | `CTkFrame` + dos `CTkLabel` |
| Regla IRCA y escala | componente Vue con `div` | `Widget` con `canvas` | `CTkCanvas` |
| Aviso y confirmación | `toast`, `modal` | `Snackbar`, `MDDialog` | `Toast` y `CTkToplevel` (ya existen) |
| Tema | atributo `data-theme` | `theme_cls.theme_style` y los tokens | `set_appearance_mode` con pares (claro, oscuro) |

Cambios que piden las librerías: `fuentes/materialdesignicons-webfont.ttf` se copia a la web y al escritorio
(es el archivo de KivyMD; el escritorio usa hoy `Segoe MDL2 Assets`). El GPS del móvil necesita `plyer` y el
permiso de ubicación (H4).

## Comportamiento

- **Pantallas y roles:** Administrativo no ve los módulos ni puede crear o eliminar muestras. El Admin.
  secundario no modifica administradores. Ocultar en pantalla no reemplaza la validación del servidor.
- **Eliminar:** siempre confirma; si no se puede, dice por qué.
- **Servidor:** la IP está en "Ajustes del servidor", no en el formulario de ingreso.
- **Botón atrás (móvil):** vuelve al paso o a la pantalla anterior; en el formulario no pierde lo escrito.

### Formulario móvil de muestra

Tres pasos: Cliente (documento y punto), Lugar (departamento, municipio, dirección y GPS) y Confirmar (tipo,
fechas y horas ya puestas). Departamento y municipio se proponen con los de la última muestra registrada en el
teléfono; el GPS y la hora son automáticos.

Camino medido en el prototipo, con cliente existente y contado como en `progress/linea_base.md`: Registrar
muestra, documento, punto, Siguiente, dirección, Siguiente, Guardar muestra. **7 toques** (hoy 16). Cambiar
departamento y municipio suma 4; un cliente nuevo suma 1 (su nombre).

### Sin conexión

Solo las muestras nuevas se guardan sin conexión; quedan en "Por enviar" (con contador), se envían una vez y
las rechazadas muestran el motivo con la opción de corregir.

## Qué se tomó de cada referente

Según `estudio/CalidadSoftware/comparacion_referentes.md` (no se probaron los productos).

| Referente | En el diseño |
|---|---|
| SampleManager | Tablero por estado; cada cifra abre su lista filtrada |
| LabWare | Formulario de campo corto por pasos |
| QBench | "Informe PDF" del resultado, con vista previa |
| SampleServe | GPS y hora automáticos (sin etiquetas QR) |
| Water Rangers | Guardar sin señal y enviar después |
| Fluix | Estado de sincronización visible: franja de sin conexión y lista "Por enviar" |
