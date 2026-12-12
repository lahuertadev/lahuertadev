from datetime import date, timedelta
from django.db import migrations

PUBLISHED_AT = date(2026, 12, 12)
TITLE = 'Los proveedores con historial ya no se pueden eliminar'


def create_news(apps, schema_editor):
    Novedad = apps.get_model('novedad', 'Novedad')
    Novedad.objects.create(
        titulo=TITLE,
        descripcion=(
            'Un proveedor que tiene compras, pagos o movimientos de vacíos ya no se puede eliminar, '
            'para no perder ese historial. El sistema te avisa qué registros tiene.'
        ),
        fecha_publicacion=PUBLISHED_AT,
        vigente_hasta=PUBLISHED_AT + timedelta(days=15),
        pantalla_nombre='Proveedores',
        pantalla_url='/supplier',
    )


def delete_news(apps, schema_editor):
    Novedad = apps.get_model('novedad', 'Novedad')
    Novedad.objects.filter(titulo=TITLE, fecha_publicacion=PUBLISHED_AT).delete()


class Migration(migrations.Migration):
    dependencies = [('novedad', '0015_novedad_tipos_gasto')]
    operations = [migrations.RunPython(create_news, delete_news)]
