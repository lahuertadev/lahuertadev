from datetime import date, timedelta
from django.db import migrations

PUBLISHED_AT = date(2026, 12, 15)
TITLE = 'Cargar una compra solo con el importe total'


def create_news(apps, schema_editor):
    Novedad = apps.get_model('novedad', 'Novedad')
    Tutorial = apps.get_model('tutorial', 'Tutorial')
    Novedad.objects.create(
        titulo=TITLE,
        descripcion=(
            'En la carga simple ya no hace falta cargar los productos: alcanza con el importe total de la compra. '
            'Si querés registrar el detalle, activá «¿Cargar detalle de productos?» y el importe se calcula con ellos.'
        ),
        fecha_publicacion=PUBLISHED_AT,
        vigente_hasta=PUBLISHED_AT + timedelta(days=30),
        pantalla_nombre='Compras',
        pantalla_url='/buy/create/simple',
        tutorial=Tutorial.objects.filter(clave='purchases').first(),
    )


def delete_news(apps, schema_editor):
    Novedad = apps.get_model('novedad', 'Novedad')
    Novedad.objects.filter(titulo=TITLE, fecha_publicacion=PUBLISHED_AT).delete()


class Migration(migrations.Migration):
    dependencies = [
        ('novedad', '0018_novedad_movimientos_cuenta_corriente_proveedor'),
        ('tutorial', '0016_tutorial_compras_solo_total'),
    ]
    operations = [migrations.RunPython(create_news, delete_news)]
