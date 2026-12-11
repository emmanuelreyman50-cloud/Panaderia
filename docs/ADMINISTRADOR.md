# Administrador

## Acceso

El panel está disponible en <http://127.0.0.1:8000/admin>.

- Si la tienda aún no tiene administrador, redirige a la configuración inicial.
- Si ya existe una cuenta pero no hay sesión, redirige al inicio de sesión.
- Si la sesión está activa, abre el panel directamente en `/admin/panel`.

Solo existe un administrador. La configuración inicial se bloquea definitivamente después de crear la cuenta.

## Configuración inicial

1. Abre `/admin`.
2. Ingresa un correo electrónico válido.
3. Define una contraseña de mínimo 8 caracteres. No se exigen mayúsculas, números ni símbolos obligatorios.
4. Confirma la contraseña.
5. Pulsa «Crear administrador».
6. Copia el código de recuperación que aparece en pantalla.

El código de recuperación se muestra una sola vez. No se guarda en texto plano: la base de datos conserva únicamente su hash. Guárdalo en un lugar privado y seguro.

## Inicio y cierre de sesión

- El inicio de sesión solicita correo y contraseña.
- La sesión se mantiene mediante una cookie `HttpOnly` y expira tras 8 horas de inactividad.
- Cada solicitud administrativa válida renueva la ventana de inactividad.
- El botón «Cerrar sesión» elimina la sesión del servidor y borra las cookies.
- No existe bloqueo automático por intentos fallidos. Si se detectan intentos sospechosos, cambia la contraseña mediante recuperación.

## Recuperar la contraseña

1. En la pantalla de inicio de sesión pulsa «Olvidé mi contraseña».
2. Ingresa el correo del administrador y el código de recuperación.
3. Define y confirma la nueva contraseña.
4. El código queda invalidado después de usarlo.
5. Al restablecer la contraseña se cierran todas las sesiones abiertas.
6. Inicia sesión con la nueva contraseña y genera un nuevo código desde el panel.

El código de recuperación es de un solo uso. Si se intenta reutilizar, el sistema responde con un error genérico para no revelar información.

## Generar un nuevo código de recuperación

1. Inicia sesión.
2. Entra a la sección «Información».
3. En el bloque de código de recuperación, escribe tu contraseña actual.
4. Pulsa «Generar nuevo código».
5. Copia el código mostrado y guárdalo.

Al generar uno nuevo, el código anterior deja de funcionar inmediatamente.

## Secciones del panel

### Dashboard

- Productos totales, activos e inactivos.
- Número de categorías y mensajes recibidos.
- Distribución de productos por categoría.
- Mensajes de los últimos 7 días.
- Últimos productos y mensajes recientes.
- Accesos rápidos para crear productos, categorías y respaldos.

### Productos

- Crear, editar y eliminar productos.
- Activar o desactivar un producto sin perder su enlace público.
- Buscar por nombre o descripción.
- Filtrar por estado o categoría.
- Subir una imagen JPG/JPEG o PNG de hasta 5 MB.
- Reemplazar o quitar la imagen.
- Los productos inactivos se muestran públicamente como «No disponible».
- La eliminación pide confirmación y borra la imagen si ya no está en uso.

### Categorías

- Crear, editar y eliminar categorías.
- Activar o desactivar una categoría.
- Subir, reemplazar o quitar la imagen de la categoría.
- Una categoría con productos asociados no se puede eliminar; primero mueve o elimina esos productos.

### Mensajes

- Listado paginado de mensajes de contacto con nombre, correo, fecha y mensaje.
- Eliminación individual con confirmación.
- El panel muestra un contador de mensajes en el menú lateral.

### Información

- Nombre de la tienda, descripción, teléfono, correo y dirección.
- Facebook, Instagram y WhatsApp.
- Logo único: subir, reemplazar o eliminar.
- Generación de un nuevo código de recuperación.

### Respaldos

- Crear un respaldo ZIP completo.
- Descargar un respaldo al equipo.
- Restaurar un respaldo local o subir un ZIP.
- Eliminar respaldos antiguos.
- Cada restauración crea un respaldo de seguridad automático del estado anterior.

Consulta [RESPALDOS.md](RESPALDOS.md) para el detalle del formato y del proceso.

## Confirmaciones y avisos

Las acciones críticas solicitan confirmación antes de ejecutarse: eliminar productos, categorías, mensajes, logo y respaldos, y restaurar un respaldo. Los resultados se muestran con notificaciones temporales de éxito, error o advertencia.

## Seguridad del panel

- Contraseñas y códigos de recuperación se almacenan con `scrypt`.
- Las sesiones usan tokens aleatorios; en la base de datos solo se guarda su hash.
- La cookie de sesión es `HttpOnly`, `SameSite=Lax` y `Secure` cuando se configura HTTPS.
- Todas las escrituras requieren un token CSRF válido.
- Las rutas administrativas verifican la sesión en el servidor, no solo en el frontend.
- Las respuestas del panel y de la API administrativa no se almacenan en caché.

## Si se pierden la contraseña y el código

La recuperación normal requiere el código. Si también se perdió, solo es posible recuperar el acceso desde el propio equipo, con acceso físico a la carpeta del proyecto:

1. Detén el servidor.
2. Haz una copia de seguridad de `database/tienda.db`.
3. Abre la base de datos con una herramienta SQLite.
4. Elimina el registro de `admin_users` y todas las filas de `sessions`.
5. Guarda los cambios y vuelve a iniciar la tienda.
6. La ruta `/admin` volverá a mostrar la configuración inicial.

Esta operación no borra productos, categorías, mensajes ni la información de la tienda. Debe hacerse únicamente con acceso físico y después de respaldar la base de datos.
