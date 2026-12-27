from django.db import migrations

# DEV-165: la factura puede salir del remito del día. Se agrega el paso del campo "Remito a
# facturar" después del Tipo de facturación. Es opcional: el campo aparece solo en las facturas
# (no en remitos ni en notas de débito o crédito) y si no está el tutorial lo saltea.

TUTORIAL_KEY = 'bills'
ROUTE = '/bill/create'
INSERT_AFTER_ELEMENT = 'bill-type'
NEW_STEP = {
    'elemento': 'bill-delivery-note', 'titulo': 'Remito a facturar',
    'descripcion': 'Si el cliente ya tiene el remito del día, elegilo acá: se cargan sus productos para que corrijas lo que '
                   'haga falta, y la factura reemplaza al remito en la cuenta corriente. Si no, dejalo en "Sin remito". '
                   'Después tocá Siguiente.',
    'avance': 'next', 'opcional': True,
}


def shift_steps(TutorialPaso, tutorial, after, offset):
    # Uno por uno y en el orden que no repite (tutorial, orden) en ningún momento.
    steps = TutorialPaso.objects.filter(tutorial=tutorial, orden__gt=after)
    for step in steps.order_by('-orden' if offset > 0 else 'orden'):
        step.orden += offset
        step.save(update_fields=['orden'])


def add_delivery_note_step(apps, schema_editor):
    Tutorial = apps.get_model('tutorial', 'Tutorial')
    TutorialPaso = apps.get_model('tutorial', 'TutorialPaso')
    tutorial = Tutorial.objects.filter(clave=TUTORIAL_KEY).first()
    if not tutorial:
        return
    previous = TutorialPaso.objects.filter(tutorial=tutorial, elemento=INSERT_AFTER_ELEMENT).first()
    if not previous:
        return
    shift_steps(TutorialPaso, tutorial, previous.orden, 1)
    TutorialPaso.objects.create(tutorial=tutorial, orden=previous.orden + 1, ruta=ROUTE, **NEW_STEP)


def remove_delivery_note_step(apps, schema_editor):
    Tutorial = apps.get_model('tutorial', 'Tutorial')
    TutorialPaso = apps.get_model('tutorial', 'TutorialPaso')
    tutorial = Tutorial.objects.filter(clave=TUTORIAL_KEY).first()
    if not tutorial:
        return
    step = TutorialPaso.objects.filter(tutorial=tutorial, elemento=NEW_STEP['elemento']).first()
    if not step:
        return
    removed_order = step.orden
    step.delete()
    shift_steps(TutorialPaso, tutorial, removed_order, -1)


class Migration(migrations.Migration):

    dependencies = [
        ('tutorial', '0019_tutorial_clientes_direccion_google'),
    ]

    operations = [
        migrations.RunPython(add_delivery_note_step, remove_delivery_note_step),
    ]
