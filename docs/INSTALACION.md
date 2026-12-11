# Instalación

## Requisitos

- Windows 10 u 11, Linux o macOS.
- Python 3.11 o superior (probado con Python 3.15.2 en Windows).
- Navegador actualizado.
- Permisos de escritura en la carpeta del proyecto.

No se necesita Node.js, npm, Docker ni un servidor de base de datos.

## Opción recomendada: run.bat

`run.bat` es el único script necesario en Windows. Al ejecutarlo:

1. Verifica que Python 3.11 o superior esté disponible.
2. Crea el entorno virtual `.venv` si no existe.
3. Instala o actualiza las dependencias de `requirements.txt`.
4. Inicia FastAPI con Uvicorn.
5. Abre el navegador en la tienda.

Pasos:

1. Descarga o copia la carpeta completa del proyecto.
2. Instala Python desde <https://www.python.org/downloads/> marcando «Add Python to PATH».
3. Haz doble clic en `run.bat`.
4. Espera a que aparezca el mensaje de servidor iniciado.
5. Abre <http://127.0.0.1:8000> si el navegador no se abrió automáticamente.

Para detener el servidor pulsa `Ctrl+C` en la ventana de comandos.

### Cambiar puerto o host

Crea un archivo `.env` a partir de `.env.example` y ajusta:

```env
TIENDA_HOST=127.0.0.1
TIENDA_PORT=8000
```

`run.bat` lee esas dos variables y Uvicorn se inicia con los mismos valores.

## Instalación manual

Útil para Linux, macOS o para ejecutar sin el script.

```powershell
py -3 -m venv .venv
& ".venv\Scripts\python.exe" -m pip install --upgrade pip
& ".venv\Scripts\python.exe" -m pip install -r requirements.txt
& ".venv\Scripts\python.exe" -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

En Linux o macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

La base de datos y las carpetas de almacenamiento se crean automáticamente en el primer arranque.

## Primera configuración

1. Abre <http://127.0.0.1:8000/admin>.
2. La tienda redirige a la configuración inicial si todavía no existe un administrador.
3. Ingresa tu correo y una contraseña de mínimo 8 caracteres.
4. Copia y guarda el código de recuperación que se muestra una única vez.
5. Inicia sesión y completa la información de la tienda en el panel.

La pantalla de configuración inicial queda bloqueada después de crear el administrador.

## Configuración opcional

Copia `.env.example` como `.env`. Todas las variables son opcionales.

| Variable | Valor por defecto | Descripción |
| --- | --- | --- |
| `TIENDA_DATABASE_PATH` | `database/tienda.db` | Ruta del archivo SQLite. Las rutas relativas se resuelven desde la raíz del proyecto. |
| `TIENDA_STORAGE_DIR` | `storage` | Carpeta de imágenes, logo y respaldos. |
| `TIENDA_HOST` | `127.0.0.1` | Host usado por `run.bat`. |
| `TIENDA_PORT` | `8000` | Puerto usado por `run.bat`. |
| `TIENDA_SECURE_COOKIES` | `false` | Marca las cookies como `Secure`. Actívalo solo con HTTPS. |
| `TIENDA_MAX_IMAGE_BYTES` | `5242880` | Tamaño máximo por imagen (5 MB). |
| `TIENDA_MAX_BACKUP_UPLOAD_BYTES` | `209715200` | Tamaño máximo de un respaldo cargado (200 MB). |
| `TIENDA_CONTACT_RATE_LIMIT` | `5` | Mensajes de contacto permitidos por visitante y ventana. |
| `TIENDA_CONTACT_RATE_WINDOW_SECONDS` | `600` | Duración de la ventana del límite de contacto. |
| `TIENDA_DEBUG` | `false` | Activa la documentación interactiva de la API en `/api/docs`. |

No es necesario definir una clave secreta: las sesiones usan tokens aleatorios almacenados como hash en SQLite y el token CSRF se genera por sesión.

## Comprobación de la instalación

1. Visita `/api/health`. Debe responder `{"ok": true, ...}`.
2. Abre `/`, `/catalogo`, `/categorias` y `/contacto`.
3. Entra a `/admin` y verifica el flujo de configuración o de inicio de sesión.
4. Crea una categoría y un producto de prueba, y luego elimínalos si no los necesitas.

## Ejecución en producción local

- Usa un único proceso de Uvicorn. No uses `--workers` con SQLite.
- Publica preferentemente en una red privada o detrás de un proxy inverso con HTTPS.
- Si usas HTTPS, define `TIENDA_SECURE_COOKIES=true`.
- Programa respaldos periódicos y guarda copias fuera del equipo.
- No expongas el panel administrativo sin protección adicional si el equipo es accesible desde internet.
