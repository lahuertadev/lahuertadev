# Novedades de la plataforma

Aplicar esta regla al terminar cualquier funcionalidad nueva o cambio funcional (ver DEV-137 y `docs/funcionalidades/novedades.md`).

## Principio
Cada cambio funcional que se entrega lleva su novedad, para que los usuarios se enteren desde el Inicio. La carga el desarrollador **en el código, con una migración de datos** de la app `novedad`, en la misma rama que el cambio. No se deja para cargarla a mano en el admin después del deploy.

## Cuándo corresponde
Sí:
- funcionalidad nueva (pantalla, flujo, acción nueva);
- cambio en un flujo existente que el usuario tiene que conocer (ej. facturar a clientes sin lista de precios);
- cambio de una regla de negocio visible (validaciones, cálculos, permisos).

No:
- ajustes visuales que se entienden solos (textos cortados con "…", colores, orden de botones, espaciados);
- refactors, fixes internos o cambios técnicos sin impacto en el uso.

Si hay dudas, preguntar al usuario antes de crearla.

## Cómo crearla
Una migración nueva en `backend/novedad/migrations/`, con `RunPython` y función de reversa. Referencia: `0002_novedades_iniciales.py` (varias novedades en una migración).

```python
from datetime import date, timedelta
from django.db import migrations

PUBLISHED_AT = date(2026, 10, 26)
TITLE = 'Facturar a clientes sin lista de precios'


def create_news(apps, schema_editor):
    Novedad = apps.get_model('novedad', 'Novedad')
    Novedad.objects.create(
        titulo=TITLE,
        descripcion='Ahora un cliente puede no tener lista de precios asignada. ...',
        fecha_publicacion=PUBLISHED_AT,
        vigente_hasta=PUBLISHED_AT + timedelta(days=30),
        pantalla_nombre='Facturación',
        pantalla_url='/bill/',
    )


def delete_news(apps, schema_editor):
    Novedad = apps.get_model('novedad', 'Novedad')
    Novedad.objects.filter(titulo=TITLE, fecha_publicacion=PUBLISHED_AT).delete()


class Migration(migrations.Migration):
    dependencies = [('novedad', '<última migración de novedad>')]
    operations = [migrations.RunPython(create_news, delete_news)]
```

- Nombre del archivo: `00XX_novedad_<tema>.py` (ej. `0004_novedad_tutoriales.py`).
- Una novedad por cambio funcional; si la rama trae varios, una migración puede crear varias.
- `vigente_hasta` va **calculado en la migración** con el número literal: el modelo histórico no ejecuta `Novedad.save()` y las migraciones no importan constantes de la app (ver `backend-architecture.md`). 30 días por defecto; 15 para un cambio chico, 45-60 para uno grande en un flujo central.
- `fecha_publicacion`: la fecha en que se espera que salga a producción. Si el deploy se demora, actualizarla antes de mergear, para que la vigencia cuente desde que el usuario puede usar el cambio.

## Contenido
- **titulo:** corto, en lenguaje de negocio, qué se puede hacer ahora (máx. 120 caracteres).
- **descripcion:** una o dos oraciones para el usuario, sin términos técnicos (máx. 500 caracteres; en el Inicio se ven dos líneas).
- **pantalla_nombre / pantalla_url:** la pantalla donde se usa el cambio (ruta del frontend, ej. `/bill/`). Vacíos si no aplica a una pantalla.
- **rol_destino:** vacío si es para todos; un rol (`administrator`, `employee`) si solo lo usa ese rol.
- **video:** opcional, el video del paso a paso (DEV-166). Ver la sección "Video del paso a paso".
- **tutorial:** el tutorial guiado del cambio, si tiene (DEV-138): en la migración, `Tutorial.objects.filter(clave='...').first()` con `apps.get_model('tutorial', 'Tutorial')`, y la migración depende de la de `tutorial` que lo crea. En el Inicio se ofrece "Ver tutorial" mientras el usuario no lo complete.

## Video del paso a paso
Convención definida en DEV-166. Al crear la novedad (y el tutorial, si tiene), evaluar si el cambio lleva un video corto que muestre el paso a paso. Lo graba un script: **no se graba a mano**.

### Cuándo corresponde
Solo si realmente lo amerita: un flujo de **varios pasos** que el texto de la novedad no alcanza a mostrar.
- Sí: facturar el remito del día, un pago repartido entre varias compras, buscar la dirección con Google Maps, una pantalla nueva con filtros y detalle (Auditoría).
- No: un cambio que se entiende con la descripción (ej. el redondeo de precios, cargar una compra solo con el total), ajustes visuales, validaciones o reglas que no cambian cómo se usa la pantalla, cosas que no se pueden grabar (la vista de impresión del navegador).

Si hay dudas, preguntar al usuario antes de grabarlo.

### Cómo crearlo
1. **Escenario:** `tools/news-videos/scenarios/<tema>.js`, con `prepare(ruta)`, `start()` y las acciones (`click`, `type`, `hover`, `scrollTo`, `sleep`). Referencia: `facturar-remito.js`. Ver `tools/news-videos/README.md`.
   - Que dure entre 15 y 30 segundos.
   - **No confirmar** operaciones con efectos reales (ARCA, cuenta corriente, stock): terminar señalando el botón sin tocarlo.
   - Datos de la base local que se vean como de prueba. Una dirección, si hace falta, pública y genérica (no la de un cliente).
   - Si para mostrar el flujo faltan datos en la base local (ej. dos compras pendientes del mismo proveedor), cargarlos por la API (no directo en la base) y avisarle al usuario qué se cargó.
2. **Grabar** con la app levantada: `cd tools/news-videos && npm run record -- <tema>`. Queda en `frontend/lahuertafrontend/public/videos/novedades/<tema>.mp4`.
3. **Revisarlo** antes de darlo por bueno: extraer cuadros con el ffmpeg de `tools/news-videos` (ver README) y mirar que el flujo se entienda, que haga el scroll y que termine en el lugar correcto.
4. **Asignarlo con una migración de datos:**
   - a la novedad: `video='/videos/novedades/<tema>.mp4'` (app `novedad`; referencia `0027_novedad_videos.py`);
   - al tutorial de esa pantalla, si tiene: `video` y, si el video muestra solo una parte del tutorial, `video_titulo` (qué muestra, ej. "Buscar la dirección con Google"). App `tutorial`; referencia `0023_tutorial_videos.py`. Ver `tutorials.md`.
5. **Commitear el MP4 en la misma rama** que la migración: el archivo viaja con el build del frontend. Si la migración llega a producción sin el archivo, el recuadro del video queda vacío.
6. Si cambia la pantalla que muestra el video, volver a correr el escenario y commitear el MP4 nuevo con el mismo nombre.

## Al proponer o cerrar una implementación
Indicar, igual que con la documentación funcional:
- si el cambio lleva novedad o no, y por qué;
- el título y la descripción propuestos, para que el usuario los apruebe antes de commitear;
- si lleva video del paso a paso o no, y por qué (ver "Video del paso a paso").
