# Base de datos

## Ubicación y motor

- Motor: SQLite 3, incluido con Python.
- Archivo por defecto: `database/tienda.db`.
- Ruta configurable con `TIENDA_DATABASE_PATH`.
- Acceso mediante SQL directo con `sqlite3`; no se usa ORM.
- El esquema se crea automáticamente al iniciar la aplicación.
- Versión del esquema: `PRAGMA user_version = 1`.

La base de datos y la carpeta `database/` se crean solas si no existen. El archivo no se versiona en Git y no contiene datos ficticios en la entrega.

## Tablas

### `store_settings`

Información general de la tienda. Solo puede existir una fila (`id = 1`).

| Columna | Tipo | Notas |
| --- | --- | --- |
| `id` | INTEGER | Clave primaria, siempre 1. |
| `business_name` | TEXT | Nombre visible. |
| `description` | TEXT | Descripción de la tienda. |
| `phone` | TEXT | Teléfono de contacto. |
| `email` | TEXT | Correo de contacto. |
| `address` | TEXT | Dirección física. |
| `facebook` | TEXT | URL de Facebook. |
| `instagram` | TEXT | URL de Instagram. |
| `whatsapp` | TEXT | URL de WhatsApp. |
| `logo_path` | TEXT | Ruta relativa dentro de `storage/logo/`. |
| `updated_at` | TEXT | Fecha UTC en formato ISO. |

### `admin_users`

Cuenta del administrador único.

| Columna | Tipo | Notas |
| --- | --- | --- |
| `id` | INTEGER | Clave primaria. |
| `email` | TEXT | Único, sin distinguir mayúsculas. |
| `password_hash` | TEXT | Hash `scrypt` con sal. |
| `recovery_code_hash` | TEXT | Hash `scrypt` del código de recuperación. |
| `recovery_used` | INTEGER | 0 activo, 1 usado. |
| `recovery_generated_at` | TEXT | Fecha UTC de generación. |
| `created_at` | TEXT | Fecha UTC de creación. |
| `password_updated_at` | TEXT | Fecha UTC del último cambio de contraseña. |

### `sessions`

Sesiones activas del panel.

| Columna | Tipo | Notas |
| --- | --- | --- |
| `id` | INTEGER | Clave primaria. |
| `token_hash` | TEXT | Hash del token de sesión, único. |
| `csrf_token` | TEXT | Token CSRF asociado a la sesión. |
| `created_at` | INTEGER | Marca de tiempo Unix. |
| `last_activity_at` | INTEGER | Última actividad. |
| `expires_at` | INTEGER | Expiración por inactividad. |

### `categories`

Categorías del catálogo.

| Columna | Tipo | Notas |
| --- | --- | --- |
| `id` | INTEGER | Clave primaria. |
| `name` | TEXT | Único, sin distinguir mayúsculas. |
| `slug` | TEXT | Único, usado en URLs. |
| `description` | TEXT | Descripción pública. |
| `image_path` | TEXT | Ruta relativa dentro de `storage/categorias/`. |
| `is_active` | INTEGER | 0 inactiva, 1 activa. |
| `created_at` | TEXT | Fecha UTC. |
| `updated_at` | TEXT | Fecha UTC. |

### `products`

Productos del catálogo. Relación 1:N con `categories`.

| Columna | Tipo | Notas |
| --- | --- | --- |
| `id` | INTEGER | Clave primaria. |
| `name` | TEXT | Nombre del producto. |
| `slug` | TEXT | Único, usado en `/producto/{slug}`. |
| `description` | TEXT | Descripción pública. |
| `price_cop` | INTEGER | Precio en pesos colombianos, mayor o igual a cero. |
| `category_id` | INTEGER | Clave foránea a `categories.id` con `ON DELETE RESTRICT`. |
| `image_path` | TEXT | Ruta relativa dentro de `storage/productos/`. |
| `is_active` | INTEGER | 0 inactivo, 1 activo. |
| `created_at` | TEXT | Fecha UTC. |
| `updated_at` | TEXT | Fecha UTC. |

Una categoría no puede eliminarse mientras tenga productos asociados. La restricción se aplica tanto en el servicio como en SQLite.

### `contact_messages`

Mensajes enviados desde el formulario público.

| Columna | Tipo | Notas |
| --- | --- | --- |
| `id` | INTEGER | Clave primaria. |
| `name` | TEXT | Nombre de la persona. |
| `email` | TEXT | Correo de contacto. |
| `message` | TEXT | Mensaje. |
| `created_at` | TEXT | Fecha UTC de recepción. |

## Relación principal

```
categories 1 ──── N products
```

- Cada producto pertenece a una única categoría.
- Una categoría puede tener muchos productos.
- No se permite borrar una categoría con productos (`ON DELETE RESTRICT`).
- Al borrar un producto no se borra su categoría.

## Índices

- `idx_categories_active`: filtros por estado de categoría.
- `idx_products_category`: productos por categoría.
- `idx_products_active_created`: productos activos ordenados por fecha.
- `idx_products_created`: productos recientes.
- `idx_messages_created`: mensajes recientes.
- `idx_sessions_expires`: limpieza de sesiones expiradas.

## Consultas útiles

Las siguientes consultas son solo de lectura o mantenimiento. Detén el servidor antes de modificar datos manualmente.

```sql
-- Ver la información de la tienda
SELECT business_name, email, phone, updated_at FROM store_settings WHERE id = 1;

-- Contar productos por categoría
SELECT c.name, COUNT(p.id) AS productos
FROM categories c
LEFT JOIN products p ON p.category_id = c.id
GROUP BY c.id
ORDER BY c.name;

-- Productos inactivos
SELECT name, slug, price_cop FROM products WHERE is_active = 0;

-- Mensajes recientes
SELECT name, email, created_at FROM contact_messages ORDER BY created_at DESC LIMIT 20;

-- Verificar la integridad de la base de datos
PRAGMA integrity_check;

-- Verificar claves foráneas
PRAGMA foreign_key_check;

-- Ver la versión del esquema
PRAGMA user_version;
```

## Copia y restauración

La forma recomendada de copiar la base de datos es crear un respaldo desde el panel. Un respaldo ZIP incluye una copia consistente de `tienda.db` y todas las imágenes.

Si se copia el archivo manualmente:

1. Detén el servidor para evitar escrituras simultáneas.
2. Copia `database/tienda.db` y la carpeta `storage/`.
3. Guarda ambos elementos juntos: las rutas de imágenes viven en la base de datos.

No copies solo `tienda.db` si quieres conservar las imágenes.

## Reiniciar la tienda desde cero

Apaga el servidor y elimina:

- `database/tienda.db`
- El contenido de `storage/productos/`, `storage/categorias/`, `storage/logo/` y `storage/backups/`.

Conserva los archivos `.gitkeep` si existen. Al volver a iniciar, se crea una base de datos limpia y la ruta `/admin` vuelve a mostrar la configuración inicial.

Antes de reiniciar, crea un respaldo si necesitas conservar la información.

## Cambios de esquema

El esquema se encuentra en `app/db/schema.sql` y se aplica con `init_database`. Para una versión futura:

1. Incrementa `PRAGMA user_version`.
2. Añade una migración explícita y compatible con bases existentes.
3. Prueba la migración sobre una copia de la base de datos.
4. Crea un respaldo antes de actualizar la tienda.

No edites `tienda.db` con el servidor en ejecución.
