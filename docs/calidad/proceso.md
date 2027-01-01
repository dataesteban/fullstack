# Proceso paulatino

## Punto de partida

Un sistema web existente, una app de escritorio y una móvil que escribían directo en MySQL. Antes de cambiarlo se
midió: 27 pruebas, sin API, sin IRCA, páginas de 1,8 MB y las [fallas iniciales](pruebas.md#fallas-halladas-en-revisión).

## Cómo se trabajó

El desarrollo usó **asistentes de IA** organizados en tres roles:

```mermaid
flowchart LR
    L[Líder<br/>define criterios y decide] --> I[Implementador<br/>código y pruebas]
    I --> R[Revisor<br/>prueba la app real, no edita código]
    R -->|cambios| L
    R -->|aprobado| C[Hito cerrado]
```

Un hito a la vez (con algún solape), cada ronda con informe escrito. Nada se daba por hecho sin evidencia ejecutada.

**Decisiones del estudiante:**

- Aprobó el alcance, incluida la corrección de los parámetros según la Resolución 2115.
- Aprobó el diseño (H2) antes de construirlo.
- Probó el envío real de correo desde la web.
- Definió el nombre del PDF, que se adjunta a mano, y el aviso si es de otro resultado.
- Pidió avisos por tipo con mensajes genéricos.
- Decidió conservar los datos existentes, sin cargar datos de ejemplo.
- Dejó las notificaciones con SweetAlert2 para después.
- Conserva el control de git: los asistentes no hacen `commit` ni `push`; la compilación del APK la corre él mismo.

## Avance por hitos

Estado al 2026-12-31.

| Hito | Qué entregó | Rondas | Estado |
|---|---|---|---|
| H0 Base | Escritorio en el repositorio y línea base | 2 | Aprobado |
| H1 Datos y API | Migraciones, IRCA, API con token y roles | 2 | Aprobado |
| H2 Diseño | Prototipos y sistema visual común | 1 | Aprobado |
| H3a Validación | Formato único de errores; web y API con las mismas reglas | 2 | Aprobado |
| H3b Web | Rediseño, tablero, PDF, correo y avisos | 3 | Aprobado |
| API (ajustes) | PDF por API, cupos, clave de envío | 3 | Aprobado |
| H4 Móvil | App sobre la API, sin credenciales | 2 | Aprobado en el PC; falta el APK |
| H5 Escritorio | App sobre la API y `.exe` | 2 | En corrección |
| H6 Sin conexión | Cola de muestras por enviar | 1 | En revisión |
| H7 Medición y documentación | Estos documentos y medidas finales | 1 | En curso |
| H8 Notificaciones | SweetAlert2 | | Pendiente |

[PENDIENTE: medida] estado final y comparación con la línea base.

## Incidente y mejora del proceso

Durante la revisión de H1, un volcado que traía `USE h2o-lab` se cargó sobre la base real. Se restauró desde la copia
previa y se comparó sin diferencias. Desde entonces las cargas pasan por un script que solo admite bases temporales y
descarta las instrucciones que cambian de base. Es un ejemplo de acción correctiva (ISO 9001, 10.2).

## Cambios de rumbo relevantes

- La validación se separó en un hito propio (H3a) antes del rediseño.
- El escritorio, que seguiría en MySQL, pasó a usar la API para no duplicar reglas ni repartir credenciales.
- La API necesitó un ajuste adicional (clave de envío) al revisar el móvil.
