# H2O-LAB móvil

## Captura sin conexión

- Solo las muestras **nuevas** se guardan sin conexión. Editar, eliminar, exportar y registrar resultados la necesitan.
- Cada muestra nueva queda en el almacenamiento privado de la app antes de enviarse y sale de **Por enviar** cuando el
  servidor la confirma. Los reintentos usan la misma clave de envío: no se duplica.
- Se envían una a una, en orden, al volver la conexión, al abrir o volver a la app y con **Enviar ahora**.
- **La app no envía cerrada ni en segundo plano**: Android no tiene aquí un servicio que lo haga. Hay que abrirla.
- El archivo de una muestra se borra solo si el servidor la confirma o si la persona la descarta.
- Si el servidor falla tres veces seguidas con la misma muestra, las demás siguen y esa se reintenta después.
- De lo guardado por otra cuenta solo se muestra cuánto hay; solo el Administrador (rol 0) puede descartarlo.
- Cada usuario ve y envía solo lo suyo. Cerrar sesión no borra lo pendiente. Desinstalar la app o borrar sus datos sí.
- Para registrar sin señal hay que haber abierto antes la app con conexión: así guarda departamentos y municipios
  (tarda cerca de un minuto la primera vez) y la sesión, que dura 24 horas.

## Pruebas

```bash
python -B -m unittest discover -s tests
```
