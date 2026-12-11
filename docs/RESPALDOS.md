# Respaldos

## Qué incluye un respaldo

Cada respaldo es un archivo ZIP creado desde el panel. Contiene:

```
respaldo_AAAAMMDD_HHMMSS_xxxxxx.zip
├── manifest.json
├── database/tienda.db
└── storage/
    ├── productos/    Imágenes de productos
    ├── categorias/   Imágenes de categorías
    └── logo/         Logo actual
```

El archivo se guarda en `storage/backups/`.

El manifiesto incluye:

| Campo | Descripción |
| --- | --- |
| `format` | Identificador `tienda-pan-backup`. |
| `format_version` | Versión del formato ZIP. |
| `schema_version` | Versión del esquema SQLite. |
| `created_at` | Fecha UTC de creación. |
| `app_version` | Versión de la aplicación. |

La copia de la base de datos se realiza con la API de respaldo de SQLite, por lo que es consistente incluso con la tienda en funcionamiento.

## Crear un respaldo

1. Inicia sesión en el panel.
2. Entra a «Respaldos».
3. Pulsa «Crear respaldo».
4. Espera la notificación de éxito.
5. El respaldo aparece en la lista con fecha y tamaño.

También existe el acceso rápido «Crear respaldo» en el dashboard.

Los respaldos no se crean automáticamente. Se recomienda crear uno:

- Antes de actualizar la tienda o las dependencias.
- Antes de una restauración.
- Después de cambios importantes de catálogo o información.
- Con una frecuencia periódica según el uso.

## Descargar un respaldo

En la lista de respaldos pulsa «Descargar». El navegador descarga el ZIP con el nombre original.

Guarda una copia fuera del equipo, por ejemplo en un disco externo o en un servicio de almacenamiento de confianza. Un respaldo que solo existe en el mismo disco no protege contra fallos del equipo.

## Restaurar un respaldo local

1. En «Respaldos», localiza el archivo de la lista.
2. Pulsa «Restaurar».
3. Confirma la acción. Se advierte que la información actual será reemplazada.
4. El sistema valida el ZIP y crea primero un respaldo de seguridad del estado actual.
5. Se reemplazan la base de datos y las imágenes.
6. La interfaz se recarga con la información restaurada.

El respaldo de seguridad se guarda en la misma lista y permite volver al estado anterior si algo no sale como se esperaba.

## Restaurar un respaldo subido

1. En «Respaldos», usa el formulario «Restaurar desde un archivo».
2. Selecciona un ZIP válido.
3. Pulsa «Validar y restaurar».
4. Confirma la acción.

El tamaño máximo por defecto es de 200 MB (`TIENDA_MAX_BACKUP_UPLOAD_BYTES`).

## Validaciones antes de restaurar

El sistema rechaza el archivo si:

- No es un ZIP legible.
- No contiene `manifest.json`.
- El manifiesto no corresponde a esta tienda o usa una versión incompatible.
- No contiene `database/tienda.db`.
- La base de datos no supera `PRAGMA integrity_check`.
- Faltan tablas requeridas o la información general de la tienda.
- La versión del esquema es incompatible.
- Contiene rutas con `..`, rutas absolutas, enlaces simbólicos o archivos no reconocidos.
- Contiene demasiados archivos o el contenido descomprimido es demasiado grande.
- Alguna imagen no es un JPG/JPEG o PNG válido, o supera el límite permitido.

Si la validación falla, la tienda actual no se modifica.

## Cómo funciona la restauración

1. El ZIP se extrae en una carpeta temporal de preparación.
2. Se valida el manifiesto, la base de datos y las imágenes.
3. Se crea un respaldo de seguridad del estado actual.
4. La base y las carpetas de imágenes actuales se mueven a una carpeta de reversión.
5. Se copian los archivos del respaldo.
6. Se comprueba la integridad de la base restaurada.
7. Si algo falla durante la aplicación, se intenta revertir al estado anterior automáticamente.
8. Al terminar, se limpian las carpetas temporales.

La restauración reemplaza por completo la base de datos y las imágenes gestionadas. No toca los archivos de la aplicación, el código ni los respaldos ya guardados.

## Eliminar respaldos

Pulsa «Eliminar» y confirma. La acción borra el ZIP de `storage/backups/` y no se puede deshacer. Conserva al menos un respaldo reciente y una copia externa.

## Recomendaciones

- Mantén al menos dos respaldos recientes en el equipo y uno fuera de él.
- Nombra o clasifica tus copias externas por fecha.
- Verifica de vez en cuando que un respaldo se puede descargar y abrir.
- No edites el contenido del ZIP manualmente.
- No restaures un respaldo de otra tienda o de una versión futura.
- Si vas a restaurar en otro equipo, copia también el proyecto y las dependencias; el ZIP solo contiene datos e imágenes.

## Limitaciones

- No hay respaldos automáticos programados.
- El ZIP no incluye la carpeta `storage/backups/` para evitar respaldos recursivos.
- Solo se incluyen las imágenes gestionadas por la tienda; los archivos ajenos a `productos`, `categorias` y `logo` no forman parte del respaldo.
- La restauración está pensada para la misma versión de esquema o una anterior compatible.
