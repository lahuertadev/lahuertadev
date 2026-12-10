from django.db import migrations

# Compras (DEV-158): la carga simple se hace con el importe total y el detalle de productos es opcional
# (interruptor al final del formulario). El paso "Productos" pasa a ser "Importe", que va antes de la
# seña en el formulario, y se suma un paso que muestra el interruptor del detalle. Los valores van
# literales: las migraciones no importan constantes de la app.

TUTORIAL_KEY = 'purchases'
ROUTE = '/buy/create/simple'

# El paso de la seña pasa a ser el del importe y el de los productos, el de la seña (mismo orden que el formulario).
AMOUNT_STEP = {
    'old': {
        'elemento': 'buy-sign', 'titulo': 'Seña',
        'descripcion': 'Si le dejaste seña al proveedor, activá el interruptor y cargá el importe.',
        'avance': 'next', 'condicion': None, 'confirmar': False,
    },
    'new': {
        'elemento': 'buy-amount', 'titulo': 'Importe',
        'descripcion': 'Escribí el importe total de la compra. Después tocá Continuar.',
        'avance': 'check', 'condicion': 'complete', 'confirmar': True,
    },
}
SIGN_STEP = {
    'old': {
        'elemento': 'buy-items', 'titulo': 'Productos',
        'descripcion': 'Cargá cada producto con su cantidad y precio. Al completar una fila se agrega otra. Después tocá Continuar.',
        'avance': 'check', 'condicion': 'complete', 'confirmar': True,
    },
    'new': AMOUNT_STEP['old'],
}
DETAIL_STEP = {
    'ruta': ROUTE, 'elemento': 'buy-detail', 'titulo': 'Detalle de productos',
    'descripcion': (
        'Es opcional: si querés registrar qué productos compraste, activá el interruptor y el importe se '
        'calcula con ellos.'
    ),
    'avance': 'next', 'solo_lectura': True,
}


def _shift_from(TutorialPaso, tutorial, order, delta):
    '''Corre el orden de los pasos desde `order`, de a uno para no chocar con el orden único.'''
    steps = TutorialPaso.objects.filter(tutorial=tutorial, orden__gte=order)
    for step in steps.order_by('-orden' if delta > 0 else 'orden'):
        step.orden += delta
        step.save(update_fields=['orden'])


def update_steps(apps, schema_editor):
    Tutorial = apps.get_model('tutorial', 'Tutorial')
    TutorialPaso = apps.get_model('tutorial', 'TutorialPaso')
    tutorial = Tutorial.objects.filter(clave=TUTORIAL_KEY).first()
    if not tutorial:
        return

    steps = TutorialPaso.objects.filter(tutorial=tutorial, ruta=ROUTE)
    sign_step = steps.filter(elemento=AMOUNT_STEP['old']['elemento']).first()
    items_step = steps.filter(elemento=SIGN_STEP['old']['elemento']).first()
    if not sign_step or not items_step:
        return

    TutorialPaso.objects.filter(pk=sign_step.pk).update(**AMOUNT_STEP['new'])
    TutorialPaso.objects.filter(pk=items_step.pk).update(**SIGN_STEP['new'])

    detail_order = items_step.orden + 1
    _shift_from(TutorialPaso, tutorial, detail_order, 1)
    TutorialPaso.objects.create(tutorial=tutorial, orden=detail_order, **DETAIL_STEP)


def restore_steps(apps, schema_editor):
    Tutorial = apps.get_model('tutorial', 'Tutorial')
    TutorialPaso = apps.get_model('tutorial', 'TutorialPaso')
    tutorial = Tutorial.objects.filter(clave=TUTORIAL_KEY).first()
    if not tutorial:
        return

    steps = TutorialPaso.objects.filter(tutorial=tutorial, ruta=ROUTE)
    detail_step = steps.filter(elemento=DETAIL_STEP['elemento']).first()
    if detail_step:
        detail_order = detail_step.orden
        detail_step.delete()
        _shift_from(TutorialPaso, tutorial, detail_order + 1, -1)

    amount_step = steps.filter(elemento=AMOUNT_STEP['new']['elemento']).first()
    sign_step = steps.filter(elemento=SIGN_STEP['new']['elemento']).first()
    if amount_step and sign_step:
        TutorialPaso.objects.filter(pk=sign_step.pk).update(**SIGN_STEP['old'])
        TutorialPaso.objects.filter(pk=amount_step.pk).update(**AMOUNT_STEP['old'])


class Migration(migrations.Migration):
    dependencies = [('tutorial', '0015_tutorial_compras_anular')]
    operations = [migrations.RunPython(update_steps, restore_steps)]
