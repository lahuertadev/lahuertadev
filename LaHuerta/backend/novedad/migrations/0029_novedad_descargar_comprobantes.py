from datetime import date, timedelta
from django.db import migrations

PUBLISHED_AT = date(2026, 12, 30)
TITLE = 'Descargar facturas y remitos desde el listado'


def create_news(apps, schema_editor):
    Novedad = apps.get_model('novedad', 'Novedad')
    Tutorial = apps.get_model('tutorial', 'Tutorial')
    Novedad.objects.create(
        titulo=TITLE,
        descripcion=(
            'En Facturación, la flecha de la columna Acción descarga la factura o el remito en PDF sin entrar '
            'al detalle.'
        ),
        fecha_publicacion=PUBLISHED_AT,
        vigente_hasta=PUBLISHED_AT + timedelta(days=15),
        pantalla_nombre='Facturación',
        pantalla_url='/bill/',
        tutorial=Tutorial.objects.filter(clave='bills').first(),
    )


def delete_news(apps, schema_editor):
    Novedad = apps.get_model('novedad', 'Novedad')
    Novedad.objects.filter(titulo=TITLE, fecha_publicacion=PUBLISHED_AT).delete()


class Migration(migrations.Migration):
    dependencies = [
        ('novedad', '0028_novedad_ultima_conexion_usuarios'),
        ('tutorial', '0024_tutorial_facturacion_descargar_desde_listado'),
    ]
    operations = [migrations.RunPython(create_news, delete_news)]
