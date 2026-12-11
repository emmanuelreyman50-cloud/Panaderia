# Problemas frecuentes

## El script run.bat se cierra de inmediato

1. Abre una consola en la carpeta del proyecto.
2. Ejecuta `run.bat` desde la consola para ver el mensaje de error.
3. Verifica que Python esté instalado y disponible.

Si aparece un mensaje de error de permisos, mueve el proyecto a una carpeta de tu usuario, por ejemplo `C:\Users\TuUsuario\Tienda de Pan`, y evita carpetas del sistema.

## «Python no se reconoce como un comando»

- Reinstala Python desde <https://www.python.org/downloads/> y marca «Add Python to PATH».
- Cierra y vuelve a abrir la consola después de instalar.
- Comprueba con:

```powershell
py --version
python --version
```

Debe aparecer una versión 3.11 o superior. Si `py` funciona pero `python` no, `run.bat` usará `py` automáticamente.

## «Se requiere Python 3.11 o superior»

Actualiza Python. El proyecto usa características modernas del lenguaje y no funciona en versiones anteriores.

## No se crea el entorno virtual

- Verifica permisos de escritura en la carpeta.
- Desactiva temporalmente el antivirus o añade una exclusión para la carpeta del proyecto.
- Si el proyecto está en OneDrive, pausa la sincronización mientras se crea `.venv`.
- Borra la carpeta `.venv` incompleta y vuelve a ejecutar `run.bat`.

## Fallan las dependencias

Mensajes como `Could not find a version that satisfies the requirement` o errores de SSL suelen indicar falta de internet, un proxy o un índice restringido.

1. Comprueba la conexión.
2. Ejecuta de nuevo:

```powershell
& ".venv\Scripts\python.exe" -m pip install -r requirements.txt
```

3. Si usas un proxy, configura las variables `HTTP_PROXY` y `HTTPS_PROXY`.
4. Como alternativa, descarga las dependencias en otro equipo y instálalas con `--no-index --find-links`.

## El puerto 8000 está ocupado

Síntoma: `[Errno 10048] error while attempting to bind on address ('127.0.0.1', 8000)`.

Opciones:

1. Cierra la otra instancia de la tienda.
2. Busca el proceso que usa el puerto:

```powershell
netstat -ano | findstr :8000
taskkill /PID <numero_de_pid> /F
```

3. Cambia el puerto en `.env`:

```env
TIENDA_PORT=8010
```

Vuelve a ejecutar `run.bat` y abre `http://127.0.0.1:8010`.

## El navegador se abre antes de que el servidor esté listo

Espera uno o dos segundos y recarga. `run.bat` espera dos segundos antes de abrir el navegador, pero un equipo lento puede tardar más.

## /admin no muestra la configuración inicial

Si ya existe un administrador, la configuración inicial está bloqueada por diseño. Usa el inicio de sesión. Si olvidaste la contraseña, usa el código de recuperación. Si perdiste ambos, consulta la sección final de [ADMINISTRADOR.md](ADMINISTRADOR.md).

## La sesión se cierra o vuelve al login

- La sesión expira tras 8 horas de inactividad. Es el comportamiento esperado.
- Verifica que el navegador acepte cookies para `127.0.0.1` o `localhost`.
- Si activaste `TIENDA_SECURE_COOKIES=true` pero abres la tienda por HTTP, el navegador no enviará las cookies. Usa HTTPS o vuelve a `false` en local.
- Borra las cookies del sitio y vuelve a iniciar sesión.
- No mezcles `localhost` y `127.0.0.1`: las cookies no se comparten entre ambos.

## Error CSRF al guardar

Síntoma: `csrf_error` o respuesta 403.

1. Recarga la página para obtener un token nuevo.
2. No envíes formularios en pestañas antiguas después de cerrar sesión.
3. Borra las cookies del sitio y vuelve a iniciar sesión.
4. Asegúrate de usar el mismo host y puerto en toda la sesión.

## No se puede guardar una imagen

Comprueba:

- Formato JPG, JPEG o PNG real. Cambiar la extensión de un archivo no lo convierte en imagen.
- Tamaño máximo de 5 MB.
- Archivo no corrupto.
- Nombre y contenido válidos.

El sistema valida la firma del archivo, no solo la extensión. Si necesitas un límite mayor, ajusta `TIENDA_MAX_IMAGE_BYTES`, pero ten en cuenta el espacio en disco y el peso de la página.

## El logo no cambia en la tienda

1. Recarga con `Ctrl+F5`.
2. Verifica que el panel muestre la nueva vista previa.
3. Comprueba que exists un archivo en `storage/logo/` y que la base guarde su ruta.
4. Si reemplazaste el logo y el navegador conserva el anterior, borra la caché del sitio.

## No se puede eliminar una categoría

La categoría tiene productos asociados. La aplicación impide borrarla para no dejar productos huérfanos.

Solución: edita esos productos para asignarlos a otra categoría o elimínalos primero. Luego elimina la categoría.

## Error «database is locked»

SQLite permite un solo escritor a la vez.

- Ejecuta una sola instancia del servidor.
- No abras la base de datos con otra herramienta mientras se escribe.
- Cierra visores SQLite, copias automáticas o sincronización de archivos.
- No uses `--workers` con Uvicorn.
- Espera unos segundos y reintenta.

Si el problema persiste, detén el servidor, crea un respaldo y comprueba la integridad con `PRAGMA integrity_check`.

## El formulario de contacto responde 429

Se alcanzó el límite de mensajes por visitante. Espera el tiempo indicado o ajusta:

```env
TIENDA_CONTACT_RATE_LIMIT=10
TIENDA_CONTACT_RATE_WINDOW_SECONDS=600
```

No aumentes el límite sin motivo: protege contra spam.

## La restauración de un respaldo falla

- Verifica que el archivo sea un ZIP de esta tienda, no un ZIP genérico.
- Comprueba que no esté dañado ni truncado.
- Revisa que pese menos de 200 MB o ajusta `TIENDA_MAX_BACKUP_UPLOAD_BYTES`.
- Asegúrate de que las imágenes internas sean JPG/PNG válidos.
- No restaures un respaldo de una versión futura del esquema.

Si la validación falla, la tienda actual no se modifica. Si la restauración ya se aplicó y el resultado no es el esperado, usa el respaldo de seguridad creado automáticamente.

## La tienda se ve lenta

- Reduce el tamaño de las imágenes antes de subirlas.
- Evita catálogos con cientos de productos en un equipo modesto.
- Revisa el espacio libre en disco.
- Cierra otros programas que bloqueen la carpeta o el archivo SQLite.
- No ejecutes la tienda desde una unidad de red lenta.

## Cambié archivos y la tienda no refleja los cambios

- El servidor debe reiniciarse tras cambios en Python.
- Los archivos CSS y JS pueden estar en caché: usa `Ctrl+F5`.
- Los cambios en plantillas se aplican al recargar, salvo que el servidor esté en modo de caché de plantillas.
- Verifica que estés editando la carpeta correcta y no una copia del proyecto.

## Cómo reiniciar todo desde cero

1. Crea un respaldo si necesitas conservar datos.
2. Detén el servidor.
3. Elimina `database/tienda.db`.
4. Vacía `storage/productos`, `storage/categorias`, `storage/logo` y `storage/backups`.
5. Vuelve a iniciar la tienda.
6. Configura el administrador otra vez.

## Dónde ver los errores

La ventana donde se ejecuta `run.bat` o Uvicorn muestra los mensajes del servidor. No se escriben archivos de log por defecto.

Para más detalle durante el desarrollo:

```env
TIENDA_DEBUG=true
```

No dejes el modo de depuración activo en un entorno accesible públicamente.

## Las pruebas fallan

Ejecuta desde la raíz del proyecto:

```powershell
& ".venv\Scripts\python.exe" -m pip install -r requirements-dev.txt
& ".venv\Scripts\python.exe" -m pytest
```

Asegúrate de no tener una versión antigua de las dependencias. Las pruebas usan directorios temporales y no deberían afectar la tienda real.
