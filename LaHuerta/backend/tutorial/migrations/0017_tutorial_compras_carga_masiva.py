from django.db import migrations

# Compras (DEV-158): el tutorial suma el camino de la carga masiva. Antes solo recorría la carga simple
# y el paso "Carga masiva" era de solo lectura, así que no se podía seguir por ahí ni había tutorial
# (ni birrete) en esa pantalla.
#
# Como en Pagos de Compras (0007), son caminos alternativos: el paso de la elección resalta las dos
# opciones y lleva a la carga simple, pero si el usuario elige la masiva el guía sigue por los pasos
# de esa ruta. El paso de solo lectura que explicaba la carga masiva se saca: resaltaba la card pero
# no dejaba tocarla. Su explicación pasa al paso de la elección, que es el primero en esa pantalla. El guardado de cada camino lleva ruta_destino al listado, para saltear el otro camino.
# Los valores van literales: las migraciones no importan constantes de la app.

TUTORIAL_KEY = 'purchases'
SELECTION_ROUTE = '/buy/create'
SIMPLE_ROUTE = '/buy/create/simple'
BULK_ROUTE = '/buy/create/bulk'
LIST_ROUTE = '/buy'

CHOICE_STEP = {
    'old': {
        'elemento': 'buy-type-simple', 'titulo': 'Carga simple',
        'descripcion': 'Para una compra a un solo proveedor. Tocá "Carga simple" para seguir.',
    },
    'new': {
        'elemento': 'buy-types', 'titulo': 'Elegí la carga',
        'descripcion': (
            'Carga simple es para una compra a un solo proveedor. Carga masiva, para cargar de una vez las compras '
            'a varios proveedores en una misma fecha (ej. el día de Mercado Central). Tocá la que vas a usar: '
            'el tutorial sigue con esa.'
        ),
    },
}

# Paso de solo lectura que se saca (se vuelve a crear al revertir).
BULK_INFO_STEP = {
    'ruta': SELECTION_ROUTE, 'elemento': 'buy-type-bulk', 'titulo': 'Carga masiva',
    'descripcion': 'Sirve para cargar de una vez las compras a varios proveedores en una misma fecha (ej. el día de Mercado Central).',
    'avance': 'next', 'solo_lectura': True,
}


def step(elemento, titulo, descripcion, avance, **extra):
    return {'ruta': BULK_ROUTE, 'elemento': elemento, 'titulo': titulo, 'descripcion': descripcion, 'avance': avance, **extra}


BULK_STEPS = [
    step('bulk-date', 'Fecha', 'Todas las compras de la carga usan esta fecha. Por defecto es la de hoy.', 'next'),
    step('bulk-supplier', 'Proveedor', 'Elegí el proveedor de la primera compra.', 'check', condicion='complete'),
    step('bulk-amount', 'Importe y seña',
         'Escribí el importe total de la compra y, si le dejaste seña, cargala al lado. Vas a ver el total y cómo '
         'queda la cuenta corriente del proveedor. Después tocá Continuar.',
         'check', condicion='complete', confirmar=True),
    step('bulk-detail', 'Detalle de productos',
         'Es opcional: si querés registrar qué productos compraste, activalo y el importe se calcula con ellos.',
         'next', solo_lectura=True),
    step('bulk-add', 'Agregar proveedor',
         'Sumá una compra por cada proveedor al que le compraste ese día. Abajo a la derecha ves el total de la carga.',
         'next', solo_lectura=True),
    step('form-confirm', 'Guardar las compras',
         'Revisá los totales y tocá "Confirmar" para guardar una compra por proveedor.',
         'event', evento='purchase-created', ruta_destino=LIST_ROUTE),
]


def _shift_from(TutorialPaso, tutorial, order, delta):
    '''Corre el orden de los pasos desde `order`, de a uno para no chocar con el orden único.'''
    steps = TutorialPaso.objects.filter(tutorial=tutorial, orden__gte=order)
    for paso in steps.order_by('-orden' if delta > 0 else 'orden'):
        paso.orden += delta
        paso.save(update_fields=['orden'])


def add_bulk_path(apps, schema_editor):
    Tutorial = apps.get_model('tutorial', 'Tutorial')
    TutorialPaso = apps.get_model('tutorial', 'TutorialPaso')
    tutorial = Tutorial.objects.filter(clave=TUTORIAL_KEY).first()
    if not tutorial:
        return

    choice = TutorialPaso.objects.filter(
        tutorial=tutorial, ruta=SELECTION_ROUTE, elemento=CHOICE_STEP['old']['elemento']
    ).first()
    simple_save = TutorialPaso.objects.filter(tutorial=tutorial, ruta=SIMPLE_ROUTE, elemento='form-confirm').first()
    if not choice or not simple_save:
        return

    TutorialPaso.objects.filter(pk=choice.pk).update(**CHOICE_STEP['new'])
    TutorialPaso.objects.filter(pk=simple_save.pk).update(ruta_destino=LIST_ROUTE)

    first_order = simple_save.orden + 1
    _shift_from(TutorialPaso, tutorial, first_order, len(BULK_STEPS))
    TutorialPaso.objects.bulk_create([
        TutorialPaso(tutorial=tutorial, orden=first_order + offset, **data)
        for offset, data in enumerate(BULK_STEPS)
    ])

    info = TutorialPaso.objects.filter(
        tutorial=tutorial, ruta=SELECTION_ROUTE, elemento=BULK_INFO_STEP['elemento']
    ).first()
    if info:
        info_order = info.orden
        info.delete()
        _shift_from(TutorialPaso, tutorial, info_order + 1, -1)


def remove_bulk_path(apps, schema_editor):
    Tutorial = apps.get_model('tutorial', 'Tutorial')
    TutorialPaso = apps.get_model('tutorial', 'TutorialPaso')
    tutorial = Tutorial.objects.filter(clave=TUTORIAL_KEY).first()
    if not tutorial:
        return

    choice = TutorialPaso.objects.filter(
        tutorial=tutorial, ruta=SELECTION_ROUTE, elemento=CHOICE_STEP['new']['elemento']
    ).first()
    if choice and not TutorialPaso.objects.filter(tutorial=tutorial, elemento=BULK_INFO_STEP['elemento']).exists():
        info_order = choice.orden
        _shift_from(TutorialPaso, tutorial, info_order, 1)
        TutorialPaso.objects.create(tutorial=tutorial, orden=info_order, **BULK_INFO_STEP)

    bulk_steps = TutorialPaso.objects.filter(tutorial=tutorial, ruta=BULK_ROUTE)
    if bulk_steps.exists():
        first_order = min(bulk_steps.values_list('orden', flat=True))
        count = bulk_steps.count()
        bulk_steps.delete()
        _shift_from(TutorialPaso, tutorial, first_order + count, -count)

    TutorialPaso.objects.filter(
        tutorial=tutorial, ruta=SELECTION_ROUTE, elemento=CHOICE_STEP['new']['elemento']
    ).update(**CHOICE_STEP['old'])
    TutorialPaso.objects.filter(tutorial=tutorial, ruta=SIMPLE_ROUTE, elemento='form-confirm').update(ruta_destino=None)


class Migration(migrations.Migration):
    dependencies = [('tutorial', '0016_tutorial_compras_solo_total')]
    operations = [migrations.RunPython(add_bulk_path, remove_bulk_path)]
