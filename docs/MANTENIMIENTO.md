# Mantenimiento

## Rutina recomendada

| Frecuencia | Tarea |
| --- | --- |
| Diaria o según uso | Revisar mensajes nuevos y el estado del catálogo. |
| Semanal | Crear un respaldo y descargarlo a un lugar externo. |
| Mensual | Revisar espacio en disco, imágenes antiguas y respaldos acumulados. |
| Antes de actualizar | Crear un respaldo, probar en una copia y revisar la versión del esquema. |
| Periódicamente | Verificar la integridad de SQLite y probar una restauración en un equipo o copia de prueba. |

## Respaldos

- Crea respaldos desde el panel, no copiando archivos con el servidor en ejecución.
- Mantén al menos un respaldo reciente dentro del equipo y otro fuera de él.
- Elimina respaldos muy antiguos solo después de confirmar que existe una copia externa.
- Prueba la restauración de vez en cuando en una copia del proyecto.
- Revisa [RESPALDOS.md](RESPALDOS.md) antes de restaurar.

## Actualizar dependencias

Versiones de referencia del proyecto:

```text
fastapi
uvicorn
python-multipart
jinja2
httpx
python-dotenv
```

Para actualizar en un entorno controlado:

```powershell
& ".venv\Scripts\python.exe" -m pip install --upgrade -r requirements.txt
& ".venv\Scripts\python.exe" -m pytest
```

Si todo pasa, reinicia el servidor y revisa la tienda y el panel.

Buenas prácticas:

- Actualiza en una copia del proyecto.
- Crea un respaldo antes de actualizar.
- Ejecuta las pruebas.
- Revisa los cambios incompatibles de las dependencias.
- No actualices en producción sin una ventana de mantenimiento.

## Actualizar el código de la tienda

1. Detén el servidor.
2. Crea un respaldo.
3. Copia los archivos nuevos sin eliminar `database/`, `storage/` ni `.env`.
4. Revisa si hay cambios de esquema o migraciones.
5. Ejecuta las pruebas.
6. Inicia la tienda y comprueba el panel, el catálogo y un producto.

No reemplaces la carpeta completa si eso elimina tus datos. Conserva siempre:

- `database/tienda.db`
- `storage/`
- `.env`

## Integridad de la base de datos

Con el servidor detenido:

```powershell
& ".venv\Scripts\python.exe" -c "import sqlite3; c=sqlite3.connect('database/tienda.db'); print(c.execute('PRAGMA integrity_check').fetchone()[0]); print(c.execute('PRAGMA foreign_key_check').fetchall()); c.close()"
```

Debe imprimir `ok` y una lista vacía.

Si hay errores:

1. Detén el servidor.
2. Copia el archivo dañado como evidencia.
3. Restaura el respaldo más reciente.
4. Si no hay respaldo, busca ayuda especializada antes de intentar reparaciones manuales.

## Limpieza de sesiones

La aplicación elimina sesiones expiradas al iniciar sesión y al validar solicitudes. Si deseas limpiar sesiones manualmente, detén el servidor y ejecuta:

```sql
DELETE FROM sessions WHERE expires_at <= strftime('%s','now');
```

No elimines sesiones activas sin motivo: cerrarás la sesión del administrador.

## Espacio en disco

Las imágenes y los respaldos son los principales consumidores.

- Revisa `storage/productos`, `storage/categorias`, `storage/logo` y `storage/backups`.
- Elimina imágenes huérfanas solo si estás seguro de que ningún producto o categoría las referencia.
- Descarga y elimina respaldos antiguos desde el panel.
- Evita subir imágenes de varios megabytes: optimízalas antes.

Para localizar imágenes referenciadas:

```sql
SELECT image_path FROM products WHERE image_path IS NOT NULL
UNION ALL
SELECT image_path FROM categories WHERE image_path IS NOT NULL
UNION ALL
SELECT logo_path FROM store_settings WHERE logo_path IS NOT NULL;
```

## Seguridad

- Usa una contraseña larga y única.
- Guarda el código de recuperación en un lugar privado.
- Genera un código nuevo si sospechas que el anterior fue visto.
- No compartas el panel ni la carpeta del proyecto.
- Si publicas la tienda, usa HTTPS y `TIENDA_SECURE_COOKIES=true`.
- Mantén el sistema operativo y Python actualizados.
- No ejecutes Uvicorn con varios workers sobre la misma base SQLite.
- No expongas `/api/docs` en producción.
- Revisa los mensajes de contacto y elimina spam.

## Registro y diagnóstico

- Los mensajes del servidor aparecen en la consola de `run.bat` o Uvicorn.
- `/api/health` confirma que el servidor responde.
- `TIENDA_DEBUG=true` activa la documentación de la API en `/api/docs`.
- Desactiva el modo de depuración después de diagnosticar.

## Cambios de esquema

El esquema actual usa `PRAGMA user_version = 1`. Para una actualización:

1. Crea un respaldo.
2. Añade la migración en el código.
3. Incrementa la versión del esquema.
4. Prueba sobre una copia de `tienda.db`.
5. Verifica que un respaldo anterior siga siendo restaurable o documenta la incompatibilidad.

No modifiques el esquema con el servidor en ejecución.

## Mover el proyecto a otro equipo

1. Detén el servidor.
2. Copia la carpeta completa del proyecto, incluyendo `database/`, `storage/` y `.env` si existe.
3. Instala Python 3.11 o superior en el nuevo equipo.
4. Ejecuta `run.bat`; el entorno virtual se crea de nuevo si es necesario.
5. Comprueba la tienda, el panel y un producto.
6. Crea un respaldo desde el nuevo equipo.

La carpeta `.venv` no es portable entre equipos o versiones de Python. Si algo falla, elimínala y deja que `run.bat` la recree.

## Producción local

- Un único proceso de Uvicorn.
- HTTPS y cookies seguras si hay acceso remoto.
- Proxy inverso con autenticación adicional para el panel si el equipo está expuesto.
- Respaldos automáticos del sistema operativo además de los respaldos de la tienda.
- Monitorización básica de disco y de `/api/health`.
- Ventana de mantenimiento para actualizaciones.
