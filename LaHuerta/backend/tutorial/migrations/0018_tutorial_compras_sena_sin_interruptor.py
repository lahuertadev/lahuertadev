from django.db import migrations

# Compras (DEV-158): en la carga simple la seña pasa a ser un campo de importe, sin el interruptor
# "¿Se dejó seña?" (vacía es sin seña), igual que en la carga masiva. El interruptor del detalle de
# productos pasa al lado de la seña. Se actualiza el texto del paso de la seña.
# Los valores van literales: las migraciones no importan constantes de la app.

TUTORIAL_KEY = 'purchases'
ROUTE = '/buy/create/simple'
ELEMENT = 'buy-sign'
OLD_DESCRIPTION = 'Si le dejaste seña al proveedor, activá el interruptor y cargá el importe.'
NEW_DESCRIPTION = 'Si le dejaste seña al proveedor, cargá cuánto. Si no, dejala vacía.'


def _update(apps, description):
    TutorialPaso = apps.get_model('tutorial', 'TutorialPaso')
    TutorialPaso.objects.filter(tutorial__clave=TUTORIAL_KEY, ruta=ROUTE, elemento=ELEMENT).update(descripcion=description)


def update_step(apps, schema_editor):
    _update(apps, NEW_DESCRIPTION)


def restore_step(apps, schema_editor):
    _update(apps, OLD_DESCRIPTION)


class Migration(migrations.Migration):
    dependencies = [('tutorial', '0017_tutorial_compras_carga_masiva')]
    operations = [migrations.RunPython(update_step, restore_step)]
