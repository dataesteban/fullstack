# Pruebas

## Estrategia

| Nivel | Qué cubre | Cómo |
|---|---|---|
| Unitarias | Cálculo de IRCA, reglas de avisos, cliente de la API, cola sin conexión | PHPUnit, `node --test`, `unittest` |
| Integración | Web y API contra MySQL: roles, validación, errores, correo simulado | PHPUnit sobre `h2o-lab-test` |
| Interfaz | Escritorio y móvil manejados con clics y toques | `unittest` y recorridos con ventana |
| Revisión independiente | La app real: navegador, escritorio, móvil en el PC, permisos llamando directo al servidor | Un rol revisor que no escribió el código |

Los comandos están en el [README](../../README.md#pruebas). No se enviaron correos reales en las pruebas.

## Cantidad al 2026-12-31

| Plataforma | Al inicio | Hoy | Última ejecución conocida |
|---|---|---|---|
| Web y API (PHPUnit) | 27 | 386 | 386 bien, en la revisión de la API |
| Reglas del front | 0 | 14 | 14 bien |
| Escritorio | 0 | 70 | [PENDIENTE: medida] al cerrar H5 |
| Móvil | 0 | 65 | 65 bien en la revisión parcial de H6 |

Las cantidades de escritorio y móvil pueden cambiar hasta cerrar esos hitos.
[PENDIENTE: medida] cobertura de líneas: no hay herramienta de cobertura instalada.

## Fallas halladas en revisión

Bloqueantes: impiden aprobar el hito. Todas las de hitos cerrados se corrigieron y se volvieron a probar.

| Hito | Bloqueantes | Ejemplos |
|---|---|---|
| H0 Base | 2 | Clave de la base en un archivo nuevo; medida que no se podía repetir |
| H1 Datos y API | 3 | Escalada de rol con `"00"`; límites no numéricos daban APTO; editar un resultado pisaba otro |
| H2 Diseño | 0 | |
| H3a Validación | 5 | Renombrar a otro cliente desde una muestra; ejecución de código por plantillas (XSS) |
| H3b Web | 6 | Marcaba el campo equivocado; rechazos sin aviso; éxito falso con la cuenta deshabilitada |
| API | 2 | El límite de intentos se evadía con tildes; se podía saber si un correo existía |
| H4 Móvil | 3 | El cambio de rol no llegaba a la app; un error se guardaba como archivo de Excel |
| H5 Escritorio | 2 | El aviso tapaba "Guardar"; el formulario se cortaba al achicar. En corrección |
| H6 Sin conexión | [PENDIENTE: medida] | En revisión |

Además, las fallas del sistema original medidas antes de cambiar: error 500 al registrar un cliente nuevo, errores en
consola en casi todas las páginas, página cortada en pantalla de teléfono, municipio que no era del departamento,
formulario del móvil tapado por el teclado y errores de MySQL a la vista.

## Capturas

### Antes

Web a 390 px, cortada:

![Web original cortada en 390 píxeles](evidencias/antes-web-390.png)

Móvil, error de MySQL a la vista:

![Error crudo de MySQL en el móvil](evidencias/antes-movil-error-crudo.png)

Formulario web original (el botón de guardar es solo un icono):

![Formulario web original](evidencias/antes-web-formulario.png)

### Después

Web, IRCA en vivo y error en el campo:

![Registro de resultado en la web](evidencias/web-irca-en-vivo.png)

Correo que recibe el cliente:

![Correo del informe](evidencias/correo-del-cliente.png)

Escritorio:

![IRCA en vivo en el escritorio](evidencias/escritorio-irca-en-vivo.png)

Móvil (ejecutado en el PC), inicio y muestras por enviar:

![Inicio del móvil](evidencias/movil-inicio.png) ![Muestras por enviar](evidencias/movil-por-enviar.png)

## Sin probar

- APK final en emulador o teléfono: GPS, permisos, botón atrás físico y guardar el Excel.
- Ciclo entre las tres plataformas sobre la misma base: [PENDIENTE: medida].
- `.exe` en un equipo sin Python instalado (se probó quitando Python del `PATH`).
- Carga, y funcionamiento en Linux.
