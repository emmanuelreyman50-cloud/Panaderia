# Informe de pruebas

**Fecha:** 10 de diciembre de 2026  
**Proyecto:** Tienda de Pan  
**Versión:** 1.0.0  
**Entorno:** Windows, Python 3.15.2, entorno virtual local

## Resumen

| Métrica | Resultado |
| --- | --- |
| Pruebas automatizadas | 72 |
| Pruebas aprobadas | 72 |
| Pruebas fallidas | 0 |
| Advertencias | 1 (deprecación externa de `starlette.testclient`) |
| Duración aproximada | 23,3 segundos |
| Comprobación de sintaxis Python | `compileall` correcto |
| Comprobación de sintaxis JavaScript | `node --check` correcto |
| Validación manual en navegador | Correcta |

Comando ejecutado:

```powershell
& ".venv\Scripts\python.exe" -m pytest
```

Resultado:

```text
72 passed, 1 warning in 23.28s
```

La advertencia proviene de `starlette.testclient` al usar `httpx` y no afecta el funcionamiento de la aplicación.

## Cobertura por suite

| Archivo | Pruebas | Área |
| --- | --- | --- |
| `tests/test_public.py` | 11 | Páginas públicas, inicio, catálogo, categorías, producto, SEO, sitemap, robots, acceso al panel. |
| `tests/test_auth.py` | 10 | Configuración inicial, código de recuperación, login, logout, sesión expirada, recuperación de un solo uso, regeneración de código. |
| `tests/test_admin_categories.py` | 11 | CRUD de categorías, slugs, duplicados, imágenes, activación, borrado bloqueado con productos. |
| `tests/test_admin_products.py` | 10 | CRUD de productos, validaciones, slugs, imágenes, filtros, paginación pública, búsqueda, estados inactivos. |
| `tests/test_admin_settings.py` | 5 | Información de la tienda, validaciones, logo: subida, reemplazo y eliminación. |
| `tests/test_messages.py` | 7 | Contacto, validaciones, honeypot, límite de solicitudes, listado y eliminación de mensajes, estadísticas del dashboard. |
| `tests/test_backups.py` | 7 | Creación, manifiesto, contenido, descarga, restauración local y por carga, rechazo de ZIP inválidos sin alterar la tienda, eliminación. |
| `tests/test_security.py` | 11 | CSRF, autorización, cabeceras, CSP, caché, SQLi, XSS, redirecciones y path traversal. |

## Casos funcionales verificados

### Tienda pública

- Página de inicio con información de la tienda, categorías y productos activos recientes.
- Catálogo con paginación, búsqueda por nombre y descripción, filtro por categoría y conservación de parámetros en la URL.
- Estado vacío diferenciado para una búsqueda sin resultados y para un catálogo sin productos.
- Página de categorías con nombre, descripción e imagen; las categorías inactivas no se muestran.
- Página individual de producto con URL compartible, canonical, Open Graph, metadatos y precio formateado en COP.
- Producto inactivo visible con la etiqueta «No disponible».
- Página 404 personalizada para productos inexistentes.
- Sitemap y robots con exclusión de `/admin`.
- Formulario de contacto con validaciones, honeypot, CSRF y límite de solicitudes.

### Autenticación y sesión

- Configuración inicial única; un segundo intento devuelve conflicto.
- Contraseña mínima de 8 caracteres y confirmación obligatoria.
- Código de recuperación mostrado una sola vez y almacenado como hash.
- Login con credenciales correctas e incorrectas.
- Cookies de sesión `HttpOnly`, `SameSite=Lax` y cookie CSRF legible.
- Logout que invalida la sesión.
- Recuperación con código de un solo uso y cierre de sesiones activas.
- Regeneración de código que invalida el anterior.
- Rechazo de sesiones expiradas.

### Panel administrativo

- Dashboard con contadores, distribución por categoría, actividad de mensajes y datos recientes.
- CRUD completo de categorías y productos.
- Slugs únicos y estables.
- Validaciones de nombre, descripción, precio, categoría y correo asociadas a campos del formulario.
- Imágenes JPG/JPEG y PNG con límite de tamaño; reemplazo y eliminación.
- Borrado de producto con limpieza de imagen.
- Borrado de categoría bloqueado si tiene productos.
- Configuración de nombre, descripción, teléfono, correo, dirección y redes sociales.
- Logo único: subida, reemplazo y eliminación con regreso al logo predeterminado.
- Listado y eliminación de mensajes de contacto.

### Respaldos

- ZIP con manifiesto, base de datos e imágenes de productos, categorías y logo.
- Copia consistente de SQLite.
- Descarga del archivo.
- Restauración local y desde un archivo cargado.
- Respaldo de seguridad automático antes de restaurar.
- Rechazo de archivos que no son ZIP, sin manifiesto o con nombres inválidos.
- Un respaldo inválido no modifica categorías, información ni datos actuales.
- Eliminación de respaldos.

### Seguridad

- Rutas administrativas sin sesión devuelven 401.
- Escrituras sin token CSRF o con token incorrecto devuelven 403.
- Cabeceras `Content-Security-Policy`, `X-Content-Type-Options`, `X-Frame-Options` y `Referrer-Policy`.
- `Cache-Control: no-store` en API y panel.
- Búsquedas con comodines y cadenas de inyección SQL no alteran los resultados esperados.
- Nombres y descripciones con HTML se escapan en las páginas.
- Redirección al login en páginas privadas sin sesión.
- Path traversal en `/media` no sirve archivos fuera de la carpeta permitida.

## Validación manual

Además de las pruebas automatizadas, se validó el flujo completo en un navegador real:

1. Configuración inicial del administrador y visualización del código de recuperación.
2. Inicio de sesión y carga del dashboard sin errores de consola.
3. Creación de una categoría y un producto desde el panel.
4. Visualización del producto en la tienda pública.
5. Búsqueda en el catálogo y estado vacío sin resultados.
6. Envío del formulario de contacto y aparición del mensaje en el panel.
7. Actualización de la información de la tienda.
8. Subida del logo y comprobación en la tienda pública.
9. Creación de un respaldo y descarga disponible.
10. Comprobación de la consola del navegador: sin errores en los flujos recorridos.

## Datos de prueba

- Las pruebas automatizadas usan `tmp_path` y una instancia de la aplicación con base de datos y almacenamiento temporales.
- Cada prueba crea sus propios datos ficticios y los elimina al finalizar.
- La base de datos real del proyecto no se modifica durante las pruebas.
- La entrega incluye `database/tienda.db` inicializada y limpia: sin administrador, sin categorías, sin productos y sin mensajes.

## Correcciones realizadas durante las pruebas

- Se ajustó el estado esperado del honeypot de contacto a `201`, coherente con la respuesta de éxito simulado.
- Se corrigió la comprobación de SEO del producto para usar Open Graph en lugar de JSON-LD inline, compatible con la CSP estricta.
- Se fijó `base_dir` de las pruebas en el directorio temporal para que las restauraciones no dejen carpetas de reversión en la raíz del proyecto.
- Se ajustó el caso de slugs duplicados para usar nombres realmente distintos antes de la normalización.
- Se sincronizó el token CSRF en las pruebas que reinician sesión.

## Limitaciones del informe

- No se realizaron pruebas de carga ni de estrés.
- No se automatizó la validación visual responsive; se revisó manualmente en el navegador.
- No se prueba el envío de correos porque la aplicación no envía correos (fuera de alcance).
- La restauración se probó con respaldos generados por la propia aplicación; no se garantiza compatibilidad con respaldos de versiones futuras.

## Conclusión

La aplicación cumple los flujos funcionales solicitados y las pruebas automatizadas cubren tienda pública, autenticación, administración, configuración, mensajes, respaldos y seguridad. No quedan fallos conocidos en el alcance entregado.
