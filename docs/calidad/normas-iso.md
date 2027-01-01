# Normas ISO aplicadas

El proyecto **no está certificado** ni se auditó contra estas normas. Se tomaron como guía; aquí está lo que tiene
evidencia y lo que no se cumple.

## ISO 9001:2015, calidad del proceso

| Numeral | Qué se hizo | Evidencia |
|---|---|---|
| 8.1 Planificación | Hitos con criterios de aceptación escritos antes de implementar | [proceso.md](proceso.md) |
| 8.3 Diseño y desarrollo | Prototipos aprobados antes de construir; decisiones anotadas | [`docs/diseno/`](../diseno/sistema.md) |
| 8.6 Liberación | Un hito se cierra solo si otro rol lo prueba en la app real y lo aprueba | [proceso.md](proceso.md) |
| 8.7 y 10.2 No conformidades y corrección | Cada hallazgo con pasos, corrección, prueba que falla sin ella y nueva revisión | [pruebas.md](pruebas.md) |
| 9.1 Seguimiento | Línea base medida antes de cambiar | [PENDIENTE: medida] comparación final |

No se cumple: no hay sistema de gestión, política de calidad, auditoría interna ni revisión por la dirección; no hay
integración continua (las pruebas se corren a mano).

## ISO/IEC 27001:2022, seguridad (controles del anexo A)

| Control | Qué se hizo | Evidencia |
|---|---|---|
| 5.15 y 8.3 Control de acceso | Tres roles validados en el servidor, web y API | `routes/web.php`, `routes/api.php`, `tests/Feature/ControlDeAccesoTest.php` |
| 5.17 y 8.5 Autenticación | Claves con bcrypt; token que vence a las 24 h y se guarda como hash; máximo 5 intentos por cuenta y 20 por IP por minuto, sin revelar si la cuenta existe | `app/Services/LoginThrottle.php`, `TokenService.php` |
| 8.9 Configuración | Registro público cerrado; con `APP_DEBUG=false` no se muestran trazas | [README](../../README.md) |
| 8.13 Copias | Copia de la base antes de cada cambio de esquema o de datos | [proceso.md](proceso.md) |
| 8.15 Registro | Cada error lleva un código que lo ubica en el log, sin claves ni tokens | `app/Exceptions/ErrorLogger.php` |
| 8.28 Codificación segura | Validación en el servidor, consultas parametrizadas, CSRF en la web, XSS por plantillas corregido, adjuntos solo PDF por contenido | `app/Http/Requests/`, [pruebas.md](pruebas.md) |
| 8.31 y 8.33 Ambientes y datos de prueba | Pruebas en bases temporales con datos `PRUEBA` | `tests/DatabaseTestCase.php` |
| 8.4 y 8.12 Fuga de credenciales | El APK y el `.exe` ya no llevan acceso a la base | `mobile/tests/`, informes de revisión |

No se cumple:

- **Sin HTTPS:** claves y tokens viajan sin cifrar por la red local.
- **Secretos en el repositorio:** `.env` y `vendor/` siguen versionados; deben retirarse del repositorio.
- **Vulnerabilidades conocidas** (consultadas el 2026-12-31): `composer audit` reporta 142 avisos en 19 paquetes y 3
  paquetes abandonados; `npm audit` reporta 130 (9 críticas), todas en dependencias de desarrollo, que incluyen las
  librerías del front compilado. PHP 7.4 y Laravel 7 no tienen soporte.
- Sin segundo factor, sin registro de quién cambió cada dato, sin análisis de riesgos ni copias automáticas.

## ISO/IEC 25010:2023, calidad del producto

| Característica | Evidencia | Falta |
|---|---|---|
| Adecuación funcional | IRCA según la Resolución 2115, probado en los bordes de cada nivel; ciclo completo con los tres roles | Validación con el laboratorio |
| Eficiencia de desempeño | Línea base de carga, peso y arranque | [PENDIENTE: medida] final; no hay pruebas de carga |
| Compatibilidad | Tres clientes sobre una API con [contrato](../api.md) | Solo Windows y Android |
| Capacidad de interacción | Un sistema de diseño; 1366x768 y 390x844; tema claro y oscuro; mensajes por campo. Registrar una muestra en el móvil pasó de 16 toques y 2 deslizamientos a 7 toques (cliente existente y lugar recordado, medido en el PC) | Pruebas con usuarios |
| Fiabilidad | Captura sin conexión sin duplicados; errores controlados con el servidor caído | Alta disponibilidad; restauración probada |
| Seguridad | Ver 27001 | Ver 27001 |
| Mantenibilidad | Reglas en servicios compartidos; pruebas automáticas | Cobertura y complejidad sin medir; [deuda](codigo-limpio.md#5-deuda-que-queda) |
| Flexibilidad | Dirección del servidor configurable; `.exe` sin Python; instalación desde base vacía | Instalador; Linux sin probar |
| Protección (*safety*) | El veredicto lo calcula el sistema, no se digita | No se analizaron riesgos de un resultado errado |

## ISO/IEC/IEEE 29119, pruebas

| Parte | Qué se hizo | Evidencia |
|---|---|---|
| 29119-2 Procesos | Planificar por criterio, ejecutar, reportar incidente y volver a probar | [pruebas.md](pruebas.md) |
| 29119-3 Documentación | Informe de implementación y de revisión por ronda, con veredicto y evidencia | Carpeta de trabajo del equipo, resumida en [proceso.md](proceso.md) |
| 29119-4 Técnicas | Valores límite (IRCA, tamaño de adjunto, cupos), particiones (roles), casos de error, exploratorias | `tests/`, informes de revisión |

No se cumple: no hay plan de pruebas maestro con el formato de la norma, ni trazabilidad formal requisito a caso, ni
medición de cobertura.
