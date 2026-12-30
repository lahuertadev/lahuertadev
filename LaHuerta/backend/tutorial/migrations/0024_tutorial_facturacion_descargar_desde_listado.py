from django.db import migrations

# Tutorial de Facturación: en desktop, la columna Acción del listado suma Descargar (la flecha), que abre el
# "Imprimir / Guardar PDF" del comprobante sin salir del listado. En mobile no hay columna de acciones: se
# descarga desde el detalle, así que el paso de mobile no cambia.

TUTORIAL_KEY = 'bills'
LIST_ROUTE = '/bill'

OLD_TITLE = 'Ver el comprobante'
OLD_DESCRIPTION = (
    'Con la lupa de cada fila ves el comprobante, listo para imprimir. Una factura ya emitida en ARCA no se '
    'puede editar ni eliminar: solo se ve.'
)
NEW_TITLE = 'Ver o descargar el comprobante'
NEW_DESCRIPTION = (
    'Con la lupa de cada fila ves el comprobante, y con la flecha lo descargás en PDF sin salir del listado. '
    'Una factura ya emitida en ARCA no se puede editar ni eliminar: solo se ve.'
)


def _detail_step(apps):
    TutorialPaso = apps.get_model('tutorial', 'TutorialPaso')
    return TutorialPaso.objects.filter(
        tutorial__clave=TUTORIAL_KEY, ruta=LIST_ROUTE, elemento='grid-detail', dispositivo='desktop',
    )


def update_step(apps, schema_editor):
    _detail_step(apps).update(titulo=NEW_TITLE, descripcion=NEW_DESCRIPTION)


def restore_step(apps, schema_editor):
    _detail_step(apps).update(titulo=OLD_TITLE, descripcion=OLD_DESCRIPTION)


class Migration(migrations.Migration):
    dependencies = [('tutorial', '0023_tutorial_videos')]
    operations = [migrations.RunPython(update_step, restore_step)]
