# Novedades de la plataforma

## Objetivo
Avisar a cada usuario, dentro de la aplicación, los cambios funcionales nuevos de la plataforma y llevar registro de quién ya los vio. Ver DEV-137.

## Alcance
- Cargar novedades con una migración de datos de la app `novedad`, junto con el cambio funcional que anuncian (también se pueden cargar o corregir desde el admin de Django).
- Listar las novedades pendientes de un usuario para el Inicio: vigentes y que todavía no marcó como vistas.
- Listar el historial completo del usuario: vistas y no vistas, vigentes y vencidas.
- Marcar una novedad como vista ("Entendido") para un usuario.
- Dirigir una novedad a un solo rol (ej. solo administración) o a todos.

- Ofrecer el tutorial guiado de la novedad ("Ver tutorial"), si tiene uno (ver `tutoriales.md`, DEV-138).
- Mostrar un video corto del paso a paso de la novedad, si tiene uno (DEV-166).

## Qué se anuncia
Solo cambios **funcionales** (ej. facturar a clientes sin lista de precios). Los ajustes visuales chicos que se entienden solos (textos cortados con "…", orden de botones en formularios) no se cargan como novedad.

## Datos

| Tabla | Qué guarda |
|---|---|
| `novedad` | Una fila por novedad: título, descripción, fecha de publicación, vigente hasta, pantalla (nombre y ruta) opcional, tutorial guiado opcional (FK a `tutorial`, la API lo devuelve como `tutorial_clave`), video opcional (ruta del frontend), rol destino opcional y si está activa. |
| `novedad_usuario` | Una fila por cada usuario que marcó una novedad como vista, con la fecha y hora (`vista_en`). Un usuario no puede tener dos filas para la misma novedad. |

Que un usuario **no tenga fila** en `novedad_usuario` para una novedad significa que todavía no la vio.

## Flujo de uso

### Publicar una novedad
La carga el desarrollador en la misma rama del cambio funcional, con una migración de datos (ver la regla `.claude/rules/platform-news.md`):
1. Crear `backend/novedad/migrations/00XX_novedad_<tema>.py` con título, descripción, fecha de publicación, vigente hasta (publicación + 30 días por defecto) y, si aplica, pantalla y rol destino.
2. La novedad llega a producción con el deploy, al aplicarse las migraciones. Si la fecha de publicación es futura, aparece recién ese día.

### Agregarle un video del paso a paso
El video lo graba un script, no se graba a mano (`tools/news-videos`, ver su `README.md`):
1. Escribir el escenario en `tools/news-videos/scenarios/<tema>.js`: qué pantalla abre, qué toca y qué escribe. Referencia: `facturar-remito.js`.
2. Con la app levantada en local, correr `npm run record -- <tema>`. Queda el MP4 en `frontend/lahuertafrontend/public/videos/novedades/<tema>.mp4` (de 20 a 30 segundos a 30 cuadros por segundo, menos de 1 MB).
3. Una migración de datos de `novedad` le pone a la novedad `video='/videos/novedades/<tema>.mp4'`. Referencia: `0027_novedad_videos.py`. Si la pantalla tiene tutorial, el mismo video se le asigna al tutorial (`video` y `video_titulo`), así sigue a mano en la sección Tutoriales cuando la novedad vence (ver `tutoriales.md`).

El video está versionado en el repo y lo sirve el frontend, así que llega a producción con el deploy, igual que la migración: no hay que subir nada desde el admin. Si cambia la pantalla, se vuelve a correr el script y se commitea el MP4 nuevo con el mismo nombre.

El admin de Django (**Novedades**) queda para corregir o desactivar una novedad ya publicada. Si se carga desde ahí y **vigente hasta** queda vacío, se completa con publicación + 30 días.

### Ver y marcar una novedad
1. El usuario entra al Inicio y, entre los avisos de cumpleaños y las tarjetas de acceso, ve el carrusel **Novedades** con sus pendientes (máximo 3, las más recientes).
2. El carrusel muestra una novedad a la vez y pasa solo a la siguiente cada 7 segundos. Se pausa con el mouse encima o al tocarlo en el celular, y se puede cambiar con las flechas, los puntos o deslizando.
3. **Ir a …** lleva a la pantalla de la novedad.
   Si la novedad tiene tutorial y el usuario todavía no lo completó, aparece **Ver tutorial**, que lo empieza (ver `tutoriales.md`).
   Si la novedad tiene video, el panel se parte en dos: el carrusel a la izquierda y el video a la derecha (en el celular, debajo). El video se reproduce solo, sin sonido y en bucle; con el botón de la esquina se ve en grande, con controles. Mientras está en grande, el carrusel no avanza. Se puede ver a x1, x1.25, x1.50, x1.75 o x2: en el video chico, el botón de abajo a la derecha pasa a la siguiente velocidad; en grande, están todas a la vista. Esa novedad se muestra lo que tarda el video a la velocidad elegida (como mínimo 7 segundos) antes de pasar a la siguiente.
4. Con **Entendido** la novedad se marca como vista para ese usuario y sale del carrusel. A los demás usuarios les sigue apareciendo.
5. Desde **Ver todas las novedades** consulta el historial completo (`/news`), con filtros Todas / No vistas / Vigentes / Vencidas. El historial es solo de consulta. Las novedades con video tienen **Ver video**: así se puede volver a ver después de tocar "Entendido" o cuando la novedad ya venció.

## Validaciones y reglas importantes
- **Vigencia:** una novedad es vigente si `fecha_publicacion <= hoy <= vigente_hasta`. Se evalúa al consultar; no hay proceso programado que active o desactive novedades.
- **Pendiente (Inicio):** activa, vigente, del rol del usuario (o para todos) y sin registro de vista de ese usuario.
- **Historial:** activa, ya publicada y del rol del usuario. Incluye vistas y vencidas.
- **Rol destino:** vacío = la ven todos. Con un rol, solo la ven los usuarios de ese rol. El superusuario ve todas.
- **Marcar como vista** solo con "Entendido" (completar un tutorial no la marca). Repetirlo no duplica el registro. Marcar una novedad inexistente o de otro rol devuelve 404.
- **Activa = No** oculta la novedad del Inicio y del historial sin borrarla.

## Endpoints involucrados
- `GET /api/news/?pending=true` — novedades pendientes para el Inicio.
- `GET /api/news/` — historial completo del usuario, con `seen` (la vio) e `is_current` (está vigente).
- `POST /api/news/{id}/mark-seen/` — marca la novedad como vista (204).

## Pantallas involucradas
- Admin de Django → Novedades (carga).
- Inicio: carrusel de novedades (`components/NewsPanel`).
- Todas las novedades: historial (`pages/novedad/NewsHistory.jsx`, ruta `/news`).

## Consideraciones
- La migración `0003_novedad_tutorial` cambia la clave de tutorial en texto por la relación con la tabla `tutorial` (DEV-138). La `0004_novedad_tutoriales` publica la novedad de los tutoriales guiados (con "Ir a Tutoriales") y le agrega a "Facturar a clientes sin lista de precios" el tutorial de Facturación (`bills`).
- Las novedades iniciales se cargan con la migración `0002_novedades_iniciales`: facturar a clientes sin lista de precios (DEV-135), vacíos por proveedor (DEV-123), listas de precios por producto (DEV-117) y carga masiva de compras (DEV-121), publicadas el 26/10/2026.
- Cada cambio funcional lleva su novedad; los ajustes visuales chicos no.
- Si no hay novedades pendientes, el carrusel no aparece. Con una sola, no muestra flechas ni puntos.
- Con la opción "reducir movimiento" del sistema operativo el carrusel no avanza solo y el video no arranca solo: muestra los controles para reproducirlo.
- La migración `0025_novedad_video` agrega el campo `video` y la `0026_novedad_video_facturar_remito` le pone el video a "Facturar el remito del día sin duplicar la deuda" (DEV-165). La `0027_novedad_videos` agrega los de "Un pago para varias compras de un proveedor", "Buscar la dirección del cliente con Google Maps" y "Auditoría: quién hizo cada cambio y cuándo".
- Solo llevan video las novedades cuyo flujo tiene varios pasos que el texto no alcanza a mostrar (ej. elegir el remito, repartir un pago entre compras). Un cambio que se entiende con la descripción (ej. el redondeo de precios) no lo lleva.
