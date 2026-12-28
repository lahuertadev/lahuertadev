from django.db import migrations

# DEV-165: el paso de Productos del tutorial de Facturación explica que en facturas y remitos el
# precio unitario se redondea para arriba a la centena.

TUTORIAL_KEY = 'bills'

ITEMS_ELEMENT = 'bill-items'
PREVIOUS_ITEMS_DESCRIPTION = (
    'Elegí el producto, la cantidad y el tipo de venta. Si el cliente tiene lista de precios el precio se completa '
    'solo; si no, lo escribís vos. Después tocá Continuar.'
)
NEW_ITEMS_DESCRIPTION = (
    'Elegí el producto, la cantidad y el tipo de venta. Si el cliente tiene lista de precios el precio se completa '
    'solo; si no, lo escribís vos. El precio se redondea para arriba a la centena ($ 2.678,88 pasa a $ 2.700), '
    'salvo en las notas de débito y crédito. Después tocá Continuar.'
)


def set_description(apps, items_description):
    Tutorial = apps.get_model('tutorial', 'Tutorial')
    TutorialPaso = apps.get_model('tutorial', 'TutorialPaso')
    tutorial = Tutorial.objects.filter(clave=TUTORIAL_KEY).first()
    if not tutorial:
        return
    TutorialPaso.objects.filter(tutorial=tutorial, elemento=ITEMS_ELEMENT).update(descripcion=items_description)


def explain_rounding(apps, schema_editor):
    set_description(apps, NEW_ITEMS_DESCRIPTION)


def restore_description(apps, schema_editor):
    set_description(apps, PREVIOUS_ITEMS_DESCRIPTION)


class Migration(migrations.Migration):

    dependencies = [
        ('tutorial', '0020_tutorial_facturacion_remito_a_facturar'),
    ]

    operations = [
        migrations.RunPython(explain_rounding, restore_description),
    ]
