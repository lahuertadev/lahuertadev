from django.db import migrations

# DEV-165: la factura puede salir del remito del día. Tutorial propio en la pantalla de Facturación,
# aparte del de la factura normal: recorre el alta de una factura eligiendo el remito a facturar.

TUTORIAL = {
    'clave': 'bills-delivery-note',
    'titulo': 'Facturar el remito del día',
    'descripcion': 'Cómo hacer la factura del remito que se entregó a la mañana: se cargan sus productos, '
                   'se corrigen las devoluciones y la factura reemplaza al remito en la cuenta corriente.',
    'seccion': 'Clientes',
    # Mismo orden que Facturación: queda justo después (se ordena por orden e id).
    'orden': 2,
}

STEPS = [
    {
        'ruta': '/bill', 'elemento': 'bill-tabs', 'titulo': 'El remito del día',
        'descripcion': 'El remito que se entrega a la mañana está en la solapa Remitos. Cuando se factura, '
                       'la factura lo reemplaza en la cuenta corriente y en el reporte del cliente, y el remito '
                       'ya no se puede editar ni eliminar.',
        'avance': 'next',
    },
    {
        'ruta': '/bill', 'elemento': 'list-add', 'titulo': 'Nueva factura',
        'descripcion': 'Tocá "Nueva Factura" para facturar el remito.',
        'avance': 'route', 'ruta_destino': '/bill/create',
    },
    {
        'ruta': '/bill/create', 'elemento': 'bill-client', 'titulo': 'Cliente',
        'descripcion': 'Elegí el cliente del remito.',
        'avance': 'check', 'condicion': 'complete',
    },
    {
        'ruta': '/bill/create', 'elemento': 'bill-type', 'titulo': 'Tipo de facturación',
        'descripcion': 'Se completa solo según la condición de IVA del cliente. Tiene que ser una factura (A, B, C '
                       'o M): el remito a facturar no aparece en remitos ni en notas de débito o crédito. '
                       'Tocá Continuar.',
        'avance': 'check', 'condicion': 'complete', 'confirmar': True,
    },
    {
        'ruta': '/bill/create', 'elemento': 'bill-delivery-note', 'titulo': 'Remito a facturar',
        'descripcion': 'Elegí el remito del día. Solo aparecen los del cliente que todavía no se facturaron: '
                       'si no hay ninguno, el cliente no tiene remitos pendientes.',
        'avance': 'check', 'condicion': 'filled',
    },
    {
        'ruta': '/bill/create', 'elemento': 'bill-date', 'titulo': 'Fecha',
        'descripcion': 'Por defecto es la de hoy. Cambiala si la factura es de otro día.',
        'avance': 'next',
    },
    {
        'ruta': '/bill/create', 'elemento': 'bill-items', 'titulo': 'Productos del remito',
        'descripcion': 'Están cargados los productos del remito, al precio de la lista del cliente (redondeado a la '
                       'centena). Corregí las cantidades o sacá lo que se devolvió, y tocá Continuar.',
        'avance': 'check', 'condicion': 'complete', 'confirmar': True,
    },
    {
        'ruta': '/bill/create', 'elemento': 'form-confirm', 'titulo': 'Generar la factura',
        'descripcion': 'Revisá el total y tocá "Confirmar". La factura se emite en ARCA y reemplaza al remito en la '
                       'cuenta corriente: la deuda del cliente pasa a ser el total de la factura.',
        'avance': 'event', 'evento': 'bill-created',
    },
]


def create_tutorial(apps, schema_editor):
    Tutorial = apps.get_model('tutorial', 'Tutorial')
    TutorialPaso = apps.get_model('tutorial', 'TutorialPaso')
    tutorial = Tutorial.objects.create(**TUTORIAL)
    for order, step in enumerate(STEPS, start=1):
        TutorialPaso.objects.create(tutorial=tutorial, orden=order, **step)


def delete_tutorial(apps, schema_editor):
    Tutorial = apps.get_model('tutorial', 'Tutorial')
    Tutorial.objects.filter(clave=TUTORIAL['clave']).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('tutorial', '0019_tutorial_clientes_direccion_google'),
    ]

    operations = [
        migrations.RunPython(create_tutorial, delete_tutorial),
    ]
