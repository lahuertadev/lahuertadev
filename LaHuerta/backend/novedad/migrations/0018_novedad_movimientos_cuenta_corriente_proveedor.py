from datetime import date, timedelta
from django.db import migrations

PUBLISHED_AT = date(2026, 12, 15)
TITLE = 'El saldo del proveedor antes y después de cada compra y pago'


def create_news(apps, schema_editor):
    Novedad = apps.get_model('novedad', 'Novedad')
    Novedad.objects.create(
        titulo=TITLE,
        descripcion=(
            'Al cargar o editar una compra o un pago a un proveedor se ve su saldo actual y con cuánto queda. '
            'Y el detalle de cada compra y de cada pago muestra cuánto subió o bajó la cuenta corriente y con qué '
            'saldo quedó: al cargarlo, editarlo, anularlo o cuando se cae un cheque.'
        ),
        fecha_publicacion=PUBLISHED_AT,
        vigente_hasta=PUBLISHED_AT + timedelta(days=30),
        pantalla_nombre='Compras',
        pantalla_url='/buy',
    )


def delete_news(apps, schema_editor):
    Novedad = apps.get_model('novedad', 'Novedad')
    Novedad.objects.filter(titulo=TITLE, fecha_publicacion=PUBLISHED_AT).delete()


class Migration(migrations.Migration):
    dependencies = [('novedad', '0017_novedad_anular_compras')]
    operations = [migrations.RunPython(create_news, delete_news)]
