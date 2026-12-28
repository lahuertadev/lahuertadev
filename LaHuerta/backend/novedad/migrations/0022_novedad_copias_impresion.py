from datetime import date, timedelta
from django.db import migrations

PUBLISHED_AT = date(2026, 12, 23)
TITLE = 'Facturas y remitos con sus copias al imprimir'


def create_news(apps, schema_editor):
    Novedad = apps.get_model('novedad', 'Novedad')
    Novedad.objects.create(
        titulo=TITLE,
        descripcion=(
            'Al imprimir una factura, nota de débito o nota de crédito de ARCA salen tres copias: Original, '
            'Duplicado y Triplicado. Los remitos salen en Original y Duplicado. Cada hoja lleva su leyenda.'
        ),
        fecha_publicacion=PUBLISHED_AT,
        vigente_hasta=PUBLISHED_AT + timedelta(days=30),
        pantalla_nombre='Facturación',
        pantalla_url='/bill/',
    )


def delete_news(apps, schema_editor):
    Novedad = apps.get_model('novedad', 'Novedad')
    Novedad.objects.filter(titulo=TITLE, fecha_publicacion=PUBLISHED_AT).delete()


class Migration(migrations.Migration):
    dependencies = [('novedad', '0021_novedad_auditoria')]
    operations = [migrations.RunPython(create_news, delete_news)]
