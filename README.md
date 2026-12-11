# Tienda de Pan

Tienda virtual profesional para una panadería artesanal. Incluye una tienda pública optimizada para compartir enlaces, un panel administrativo privado y una base de datos SQLite local. Todo el sistema funciona en un único servidor FastAPI y no necesita servicios externos, frameworks de frontend ni conexión a internet después de instalar las dependencias.

## Características principales

- Tienda pública responsive: inicio, catálogo, categorías, detalle de producto y contacto.
- Catálogo con búsqueda en SQLite, filtro inmediato por categoría y paginación de 12 productos.
- Productos inactivos visibles como «No disponible», sin desaparecer de los enlaces compartidos.
- Precios en pesos colombianos con formato `$150.000 COP`.
- Formulario de contacto con honeypot, límite de solicitudes y almacenamiento local.
- Panel privado con un único administrador, sesiones de 8 horas de inactividad y protección CSRF.
- CRUD completo de productos y categorías, con imágenes JPG/JPEG/PNG de hasta 5 MB.
- Configuración de la tienda, logo reemplazable y redes sociales.
- Respaldos ZIP completos y restauración validada con respaldo de seguridad automático.
- SQLite local con SQL directo, sin ORM.
- Frontend en HTML5, CSS3 y JavaScript vanilla con módulos ES nativos.

## Inicio rápido en Windows

1. Instala Python 3.11 o superior desde <https://www.python.org/downloads/> y marca «Add Python to PATH».
2. Haz doble clic en `run.bat`.
3. El script crea el entorno virtual, instala las dependencias, inicia el servidor y abre el navegador.
4. Abre <http://127.0.0.1:8000/admin> para crear la cuenta de administrador.

La primera vez se muestra un código de recuperación. Guárdalo en un lugar seguro: no se vuelve a mostrar.

Para detener el servidor pulsa `Ctrl+C` en la ventana de `run.bat`.

## Requisitos

- Windows 10 u 11 (también funciona en Linux o macOS con los comandos manuales).
- Python 3.11 o superior.
- Navegador moderno.
- Espacio en disco para la base de datos, las imágenes y los respaldos.

No se requiere Node.js, Docker, MySQL, PostgreSQL ni ningún servicio en la nube.

## Estructura del proyecto

```
Tienda de Pan/
├── app/                  Backend FastAPI por capas
│   ├── api/              Routers públicos y administrativos
│   ├── db/               Conexión SQLite y esquema
│   ├── repositories/     Consultas SQL
│   ├── schemas/          Validación de entradas
│   ├── security/         Hash, CSRF, límites e imágenes
│   ├── services/         Reglas de negocio
│   └── utils/            Utilidades compartidas
├── database/             Base de datos SQLite local
├── docs/                 Documentación del proyecto
├── frontend/
│   ├── static/           CSS, JavaScript, imágenes y logotipos
│   └── templates/        Plantillas Jinja2 públicas y del panel
├── storage/              Imágenes, logo y respaldos
├── tests/                Pruebas funcionales con pytest
├── .env.example          Configuración opcional de ejemplo
├── requirements.txt      Dependencias de ejecución
├── requirements-dev.txt  Dependencias de pruebas
├── pytest.ini            Configuración de pytest
└── run.bat               Inicio portable en Windows
```

## Rutas principales

| Ruta | Descripción |
| --- | --- |
| `/` | Página de inicio |
| `/catalogo` | Catálogo con búsqueda, filtro y paginación |
| `/categorias` | Categorías públicas activas |
| `/producto/{slug}` | Detalle de producto con URL compartible |
| `/contacto` | Formulario de contacto |
| `/admin` | Entrada al panel: configuración, login o panel |
| `/admin/panel` | Panel administrativo privado |
| `/sitemap.xml` | Mapa del sitio |
| `/robots.txt` | Reglas para buscadores |
| `/api/health` | Diagnóstico del servidor |
| `/api/docs` | Documentación técnica de la API (solo con `TIENDA_DEBUG=true`) |

## Documentación

- [Instalación](docs/INSTALACION.md)
- [Administrador](docs/ADMINISTRADOR.md)
- [Base de datos](docs/BASE_DE_DATOS.md)
- [Arquitectura](docs/ARQUITECTURA.md)
- [Respaldos](docs/RESPALDOS.md)
- [Problemas frecuentes](docs/PROBLEMAS_FRECUENTES.md)
- [Mantenimiento](docs/MANTENIMIENTO.md)
- [Informe de pruebas](docs/INFORME_PRUEBAS.md)

## Configuración opcional

Copia `.env.example` como `.env` y ajusta solo lo que necesites. Todas las variables son opcionales. Las más útiles son:

```env
TIENDA_PORT=8000
TIENDA_SECURE_COOKIES=false
TIENDA_DEBUG=false
```

## Pruebas

```powershell
& ".venv\Scripts\python.exe" -m pytest
```

Las pruebas usan una base de datos y un almacenamiento temporales; no modifican la tienda real. Consulta el [informe de pruebas](docs/INFORME_PRUEBAS.md).

## Alcance

Esta versión no incluye carrito de compras, pagos, pedidos, facturación, cuentas de clientes, inventario avanzado ni integraciones externas. Está pensada como catálogo digital con contacto directo y administración local.

## Seguridad en producción

La tienda está diseñada para ejecutarse en local o en un servidor privado de confianza. Si se publica en internet:

- Usa HTTPS y configura `TIENDA_SECURE_COOKIES=true`.
- Ejecuta un único proceso de Uvicorn, porque SQLite es local y no admite escritura concurrente entre varios procesos.
- Mantén el panel administrativo detrás de una red privada o un proxy con autenticación adicional.
- Realiza respaldos periódicos y guarda una copia fuera del equipo.
