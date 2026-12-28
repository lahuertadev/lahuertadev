from datetime import date, timedelta
from django.db import migrations

PUBLISHED_AT = date(2026, 12, 27)
TITLE = 'Precios de facturas y remitos redondeados a la centena'


def create_news(apps, schema_editor):
    Novedad = apps.get_model('novedad', 'Novedad')
    Tutorial = apps.get_model('tutorial', 'Tutorial')
    Novedad.objects.create(
        titulo=TITLE,
        descripcion=(
            'En facturas y remitos, el precio unitario de cada producto se redondea para arriba a la centena: '
            '$ 2.678,88 pasa a $ 2.700. Las notas de débito y crédito mantienen el precio cargado.'
        ),
        fecha_publicacion=PUBLISHED_AT,
        vigente_hasta=PUBLISHED_AT + timedelta(days=30),
        pantalla_nombre='Facturación',
        pantalla_url='/bill/',
        tutorial=Tutorial.objects.filter(clave='bills').first(),
    )


def delete_news(apps, schema_editor):
    Novedad = apps.get_model('novedad', 'Novedad')
    Novedad.objects.filter(titulo=TITLE, fecha_publicacion=PUBLISHED_AT).delete()


class Migration(migrations.Migration):
    dependencies = [
        ('novedad', '0023_novedad_facturar_remito'),
        ('tutorial', '0021_tutorial_facturacion_redondeo_precios'),
    ]
    operations = [migrations.RunPython(create_news, delete_news)]
