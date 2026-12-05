from django.db import migrations

# Compras (DEV-159): una compra no se elimina, se anula con un motivo y queda como registro. Cambian
# los textos de la acción del listado (el botón sigue marcado con data-tour="grid-delete") y del paso
# de mobile que la nombra. Los valores van literales: las migraciones no importan constantes de la app.

TUTORIAL_KEY = 'purchases'
LIST_ROUTE = '/buy'

STEPS = [
    {
        'elemento': 'grid-delete',
        'old': {
            'titulo': 'Eliminar',
            'descripcion': 'Con el tacho eliminás cada compra. Antes de borrar, el sistema te pide confirmación.',
        },
        'new': {
            'titulo': 'Anular',
            'descripcion': (
                'Con Anular dejás la compra sin efecto: no se borra, queda como registro con el motivo que '
                'escribas. Su deuda se descuenta de la cuenta corriente del proveedor y lo que le aplicaban '
                'sus pagos queda a cuenta.'
            ),
        },
    },
    {
        'elemento': 'grid-row',
        'old': {
            'titulo': 'Ver, editar o eliminar',
            'descripcion': 'Tocá una fila para abrir el detalle de cada compra: desde ahí podés editarlo o eliminarlo.',
        },
        'new': {
            'titulo': 'Ver, editar o anular',
            'descripcion': 'Tocá una fila para abrir el detalle de la compra: desde ahí podés editarla o anularla.',
        },
    },
]


def _update(apps, version):
    TutorialPaso = apps.get_model('tutorial', 'TutorialPaso')
    for step in STEPS:
        TutorialPaso.objects.filter(
            tutorial__clave=TUTORIAL_KEY, ruta=LIST_ROUTE, elemento=step['elemento'],
        ).update(**step[version])


def update_steps(apps, schema_editor):
    _update(apps, 'new')


def restore_steps(apps, schema_editor):
    _update(apps, 'old')


class Migration(migrations.Migration):
    dependencies = [('tutorial', '0014_tutorial_pagos_clientes_anular_varios_cheques')]
    operations = [migrations.RunPython(update_steps, restore_steps)]
