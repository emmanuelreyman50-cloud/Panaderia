# Arquitectura

## Visión general

La aplicación es un monolito ligero con dos caras servidas por el mismo proceso FastAPI:

1. **Tienda pública** renderizada en el servidor con Jinja2 y mejorada con JavaScript vanilla.
2. **Panel administrativo** servido como una página estática interna que consume la API con `fetch`.

La API REST y el frontend comparten host y puerto. No hay un segundo servidor, un bundler ni un framework de frontend.

```
Navegador
   │
   ├── HTML (Jinja2) ──► FastAPI ──► Servicios ──► Repositorios ──► SQLite
   ├── CSS y JS locales
   └── fetch /api/...  ──► Routers ──► Servicios ──► Repositorios ──► SQLite
                                      │
                                      ├── storage/ (imágenes y respaldos)
                                      └── seguridad (hash, sesiones, CSRF, límites)
```

## Capas del backend

| Carpeta | Responsabilidad |
| --- | --- |
| `app/api/` | Routers HTTP, dependencias y formato de respuestas. |
| `app/services/` | Reglas de negocio, validaciones y coordinación de repositorios. |
| `app/repositories/` | Consultas SQL y acceso a datos. |
| `app/db/` | Conexión SQLite, transacciones y esquema. |
| `app/security/` | Hash de contraseñas, CSRF, límite de solicitudes y validación de imágenes. |
| `app/schemas/` | Modelos Pydantic de entrada. |
| `app/utils/` | Normalización de texto, slugs, precios y fechas. |
| `app/config.py` | Configuración portable y lectura opcional de `.env`. |
| `app/errors.py` | Errores de aplicación y respuestas uniformes. |
| `app/pages.py` | Rutas HTML, redirecciones, sitemap y robots. |
| `app/main.py` | Fábrica de la aplicación, middleware, manejadores y montajes. |

### Flujo de una solicitud

1. Uvicorn recibe la solicitud.
2. La fábrica `create_app()` aplica middleware de seguridad, caché y CSRF.
3. El router valida la entrada y, si es una escritura, verifica sesión y CSRF.
4. El servicio aplica reglas de negocio y validaciones.
5. El repositorio ejecuta SQL parametrizado dentro de una transacción.
6. El serializador construye la respuesta pública o administrativa.
7. Se devuelve JSON con el formato `{ok, data}` o `{ok, error}`.

### Formato de respuesta

Éxito:

```json
{
  "ok": true,
  "data": {}
}
```

Error:

```json
{
  "ok": false,
  "error": {
    "code": "validation_error",
    "message": "Descripción legible",
    "details": {
      "campo": "Mensaje para el formulario"
    }
  }
}
```

Los errores de validación usan las mismas claves que los campos de los formularios (`name`, `price`, `email`, etc.) para que el frontend pueda resaltarlos.

## Frontend público

- Plantillas Jinja2 en `frontend/templates/public/`.
- Página base con metadatos SEO, Open Graph, canonical, CSS local y navegación responsive.
- El inicio, catálogo, categorías y producto se renderizan en el servidor.
- El catálogo se hidrata con JavaScript para búsqueda, filtro y paginación sin recargar.
- El formulario de contacto envía JSON a la API con token CSRF.
- Las imágenes se sirven desde `/static/img/` o `/media/...`.

### Organización del JavaScript

```
frontend/static/js/
├── core/
│   ├── api.js        fetch con CSRF, errores y respuestas
│   ├── dom.js        utilidades de DOM, errores de campo y botones
│   ├── format.js     formato de precios y fechas
│   └── toast.js      notificaciones temporales
├── components/
│   └── cards.js      tarjetas de producto y categoría
├── pages/
│   ├── home.js
│   ├── catalogo.js
│   ├── contacto.js
│   └── producto.js
├── admin/
│   ├── setup.js
│   ├── login.js
│   ├── recover.js
│   └── panel.js
└── site.js           comportamiento general del sitio
```

Se usan módulos ES nativos (`type="module"`), sin empaquetador.

## Panel administrativo

El panel se sirve en `/admin/panel` como una sola página. Las secciones (Dashboard, Productos, Categorías, Mensajes, Información y Respaldos) se conmutan por JavaScript y actualizan la URL con un hash. La lógica principal está en `frontend/static/js/admin/panel.js`.

El panel:

- Carga datos desde `/api/admin/...`.
- Renueva cookies de sesión y CSRF al renderizar.
- Usa un diálogo de confirmación reutilizable para acciones críticas.
- Muestra notificaciones de éxito, error o advertencia.
- Redirige al login si la sesión deja de ser válida.

## Rutas HTML

| Ruta | Método | Descripción |
| --- | --- | --- |
| `/` | GET | Inicio. |
| `/catalogo` | GET | Catálogo con filtros iniciales desde la URL. |
| `/categorias` | GET | Categorías activas. |
| `/contacto` | GET | Formulario de contacto. |
| `/producto/{slug}` | GET | Detalle de producto. |
| `/admin` | GET | Redirección según el estado del administrador. |
| `/admin/configuracion-inicial` | GET | Configuración inicial. |
| `/admin/iniciar-sesion` | GET | Login. |
| `/admin/recuperar-contrasena` | GET | Recuperación local. |
| `/admin/panel` | GET | Panel privado. |
| `/sitemap.xml` | GET | Mapa del sitio. |
| `/robots.txt` | GET | Reglas para buscadores. |

## API pública

Prefijo: `/api/public`.

| Método | Ruta | Descripción |
| --- | --- | --- |
| GET | `/settings` | Información pública de la tienda. |
| GET | `/home` | Categorías destacadas, productos recientes y contadores. |
| GET | `/categories` | Categorías activas. |
| GET | `/products/featured` | Productos destacados. |
| GET | `/products` | Catálogo con `page`, `page_size`, `search` y `category`. |
| GET | `/products/{slug}` | Detalle público por slug. |
| POST | `/contact` | Guarda un mensaje; requiere CSRF. |

## API de autenticación

| Método | Ruta | Descripción |
| --- | --- | --- |
| GET | `/api/auth/csrf` | Obtiene o renueva el token CSRF. |
| GET | `/api/admin/setup-status` | Indica si ya existe administrador. |
| POST | `/api/admin/setup` | Crea el administrador una única vez. |
| POST | `/api/admin/login` | Inicia sesión. |
| POST | `/api/admin/logout` | Cierra la sesión. |
| GET | `/api/admin/session` | Consulta la sesión actual. |
| POST | `/api/admin/recover` | Restablece la contraseña con código de recuperación. |
| POST | `/api/admin/recovery-code` | Genera un nuevo código de recuperación. |

## API administrativa

| Método | Ruta | Descripción |
| --- | --- | --- |
| GET | `/api/admin/dashboard` | Estadísticas y datos del dashboard. |
| GET | `/api/admin/messages` | Mensajes paginados. |
| DELETE | `/api/admin/messages/{id}` | Elimina un mensaje. |
| GET/POST | `/api/admin/products` | Lista o crea productos. |
| GET/PUT/DELETE | `/api/admin/products/{id}` | Consulta, actualiza o elimina. |
| PATCH | `/api/admin/products/{id}/status` | Activa o desactiva. |
| POST/DELETE | `/api/admin/products/{id}/image` | Reemplaza o quita la imagen. |
| GET/POST | `/api/admin/categories` | Lista o crea categorías. |
| GET/PUT/DELETE | `/api/admin/categories/{id}` | Consulta, actualiza o elimina. |
| PATCH | `/api/admin/categories/{id}/status` | Activa o desactiva. |
| POST/DELETE | `/api/admin/categories/{id}/image` | Reemplaza o quita la imagen. |
| GET/PUT | `/api/admin/settings` | Consulta o actualiza la información. |
| POST/DELETE | `/api/admin/settings/logo` | Sube, reemplaza o elimina el logo. |
| GET/POST | `/api/admin/backups` | Lista o crea respaldos. |
| GET | `/api/admin/backups/{filename}/download` | Descarga un respaldo. |
| POST | `/api/admin/backups/{filename}/restore` | Restaura un respaldo local. |
| POST | `/api/admin/backups/restore-upload` | Restaura un ZIP subido. |
| DELETE | `/api/admin/backups/{filename}` | Elimina un respaldo. |

## Seguridad

- **Contraseñas:** `hashlib.scrypt` con sal aleatoria. Comparación en tiempo constante.
- **Código de recuperación:** 12 caracteres en tres bloques, almacenado como hash y de un solo uso.
- **Sesiones:** token aleatorio de 32 bytes; se guarda su SHA-256. Expiración deslizante de 8 horas.
- **Cookies:** sesión `HttpOnly`; CSRF legible por JavaScript; `SameSite=Lax`; `Secure` opcional.
- **CSRF:** doble envío combinado con token de sesión y cabecera `X-CSRF-Token`.
- **SQL:** todas las consultas usan parámetros; las búsquedas escapan comodines de `LIKE`.
- **XSS:** Jinja2 escapa por defecto; el contenido dinámico del frontend usa `textContent`.
- **CSP:** `default-src 'self'`, `script-src 'self'`, `style-src 'self'`, `img-src 'self' data:`. No hay scripts ni estilos inline.
- **Subidas:** validación de firma y dimensiones de PNG/JPEG, tipo permitido y límite de 5 MB.
- **Rutas privadas:** cada endpoint administrativo valida la sesión y las escrituras validan CSRF.
- **Contacto:** honeypot silencioso y límite de solicitudes por IP.
- **Caché:** respuestas públicas y administrativas sensibles usan `Cache-Control: no-store`.
- **Errores:** los errores de autenticación y recuperación no revelan si un correo existe.

## Decisiones de diseño

- **SQLite:** portabilidad, copia simple y cero configuración. Se usa una conexión por solicitud y transacciones cortas.
- **Sin ORM:** control explícito del SQL y dependencias mínimas.
- **Jinja2 para páginas públicas:** permite SEO real y URLs compartibles sin depender de JavaScript.
- **SPA interna solo para el panel:** evita recargas y mantiene el frontend simple.
- **Almacenamiento local:** las imágenes viven en `storage/` y la base guarda rutas relativas.
- **Respaldos ZIP:** un único archivo transportable con manifiesto, base de datos e imágenes.
- **Sin historial de auditoría:** el alcance no lo requiere y se mantiene la base simple.

## Pruebas

- `pytest` con `TestClient` de FastAPI.
- Base de datos, almacenamiento y respaldos en directorios temporales.
- Cobertura funcional de tienda pública, autenticación, CRUD, configuración, mensajes, respaldos, seguridad y CSRF.
- Los datos ficticios se crean y se eliminan con cada prueba; la base real no se modifica.

Consulta [INFORME_PRUEBAS.md](INFORME_PRUEBAS.md).
