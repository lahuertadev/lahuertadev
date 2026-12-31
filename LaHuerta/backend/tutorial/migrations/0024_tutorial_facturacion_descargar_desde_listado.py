from django.db import migrations

# Tutorial de Facturación: después de generar la factura sigue en el comprobante y vuelve al listado para
# recorrer las acciones de la fila, incluida Descargar (la flecha), que baja el PDF sin salir del listado.
# - Al guardar, la pantalla abre el comprobante: el remito en /bill/detail/:id y la factura emitida en
#   /bill/invoice/:id (el detalle redirige). Hay un paso para cada uno; el guía pasa solo al que corresponde.
# - Los dos pasos de "Ver el comprobante" del principio se sacan: el recorrido de las acciones los reemplaza.
# - En mobile no hay columna de acciones: se toca la fila y se descarga desde el comprobante.
# - Video del paso a paso: tools/news-videos/scenarios/facturacion.js.

TUTORIAL_KEY = 'bills'
VIDEO = '/videos/novedades/facturacion.mp4'

# Pasos del principio que se sacan (orden 2 y 3), para la reversa.
REMOVED_STEPS = [
    {
        'orden': 2, 'ruta': '/bill', 'elemento': 'grid-detail', 'titulo': 'Ver el comprobante',
        'descripcion': 'Con la lupa de cada fila ves el comprobante, listo para imprimir. Una factura ya emitida '
                       'en ARCA no se puede editar ni eliminar: solo se ve.',
        'avance': 'next', 'solo_lectura': True, 'listo_cuando': 'grid-row', 'dispositivo': 'desktop',
    },
    {
        'orden': 3, 'ruta': '/bill', 'elemento': 'grid-row', 'titulo': 'Ver el comprobante',
        'descripcion': 'Tocá una fila para ver el comprobante, listo para imprimir. Una factura ya emitida en '
                       'ARCA no se puede editar ni eliminar: solo se ve.',
        'avance': 'next', 'solo_lectura': True, 'dispositivo': 'mobile',
    },
]
# Los pasos 4 a 9 (Nueva factura … Generar la factura) quedan como 2 a 7.
KEPT_FROM, KEPT_TO = 4, 9
SHIFT = len(REMOVED_STEPS)

BACK_TO_LIST = (
    'Con "Imprimir / Guardar PDF" lo imprimís o lo guardás. Tocá "Volver al listado" para ver qué podés hacer '
    'desde ahí.'
)
NEW_STEPS = [
    {
        'ruta': '/bill/detail/:id', 'elemento': 'bill-back-to-list', 'titulo': 'El comprobante',
        'descripcion': f'Este es el comprobante. {BACK_TO_LIST}',
        'avance': 'route', 'ruta_destino': '/bill',
    },
    {
        'ruta': '/bill/invoice/:id', 'elemento': 'bill-back-to-list', 'titulo': 'La factura',
        'descripcion': f'Esta es la factura emitida en ARCA, con su CAE. {BACK_TO_LIST}',
        'avance': 'route', 'ruta_destino': '/bill',
    },
    {
        'ruta': '/bill', 'elemento': 'grid-detail', 'titulo': 'Ver el comprobante',
        'descripcion': 'Con la lupa de cada fila abrís el comprobante, listo para imprimir. Una factura ya emitida '
                       'en ARCA no se puede editar ni eliminar: solo se ve.',
        'avance': 'next', 'solo_lectura': True, 'listo_cuando': 'grid-row', 'dispositivo': 'desktop',
    },
    {
        'ruta': '/bill', 'elemento': 'grid-download', 'titulo': 'Descargar el PDF',
        'descripcion': 'Con la flecha descargás el comprobante en PDF sin salir del listado. El archivo se guarda '
                       'con el tipo, el cliente y la fecha (ej. "Factura A Kona 30-12-26").',
        'avance': 'next', 'solo_lectura': True, 'listo_cuando': 'grid-row', 'dispositivo': 'desktop',
        'opcional': True,
    },
    {
        'ruta': '/bill', 'elemento': 'grid-edit', 'titulo': 'Editar',
        'descripcion': 'Con el lápiz editás un remito mientras no se haya facturado. El tipo de comprobante no se '
                       'cambia: para facturar un remito, hacé una nueva factura y elegilo.',
        'avance': 'next', 'solo_lectura': True, 'listo_cuando': 'grid-row', 'dispositivo': 'desktop',
        'opcional': True,
    },
    {
        'ruta': '/bill', 'elemento': 'grid-delete', 'titulo': 'Eliminar',
        'descripcion': 'Con el tacho eliminás un remito que no tenga pagos ni esté facturado. Antes de borrar, el '
                       'sistema te pide confirmación.',
        'avance': 'next', 'solo_lectura': True, 'listo_cuando': 'grid-row', 'dispositivo': 'desktop',
        'opcional': True,
    },
    {
        'ruta': '/bill', 'elemento': 'grid-row', 'titulo': 'Ver o descargar el comprobante',
        'descripcion': 'Tocá una fila para abrir el comprobante: desde ahí lo imprimís o lo guardás en PDF. Un '
                       'remito sin facturar también se edita o se elimina desde ahí.',
        'avance': 'next', 'solo_lectura': True, 'dispositivo': 'mobile',
    },
]


def update_tutorial(apps, schema_editor):
    Tutorial = apps.get_model('tutorial', 'Tutorial')
    TutorialPaso = apps.get_model('tutorial', 'TutorialPaso')
    tutorial = Tutorial.objects.get(clave=TUTORIAL_KEY)
    steps = TutorialPaso.objects.filter(tutorial=tutorial)

    steps.filter(orden__in=[step['orden'] for step in REMOVED_STEPS]).delete()
    # De a uno y de menor a mayor: el orden es único por tutorial.
    for step in steps.filter(orden__gte=KEPT_FROM, orden__lte=KEPT_TO).order_by('orden'):
        step.orden -= SHIFT
        step.save(update_fields=['orden'])

    first_new = KEPT_TO - SHIFT + 1
    for order, step in enumerate(NEW_STEPS, start=first_new):
        TutorialPaso.objects.create(tutorial=tutorial, orden=order, **step)

    tutorial.video = VIDEO
    tutorial.save(update_fields=['video'])


def restore_tutorial(apps, schema_editor):
    Tutorial = apps.get_model('tutorial', 'Tutorial')
    TutorialPaso = apps.get_model('tutorial', 'TutorialPaso')
    tutorial = Tutorial.objects.get(clave=TUTORIAL_KEY)
    steps = TutorialPaso.objects.filter(tutorial=tutorial)

    steps.filter(orden__gt=KEPT_TO - SHIFT).delete()
    for step in steps.filter(orden__gte=KEPT_FROM - SHIFT).order_by('-orden'):
        step.orden += SHIFT
        step.save(update_fields=['orden'])
    for step in REMOVED_STEPS:
        TutorialPaso.objects.create(tutorial=tutorial, **step)

    tutorial.video = None
    tutorial.save(update_fields=['video'])


class Migration(migrations.Migration):
    dependencies = [('tutorial', '0023_tutorial_videos')]
    operations = [migrations.RunPython(update_tutorial, restore_tutorial)]
