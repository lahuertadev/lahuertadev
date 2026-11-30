from datetime import date, timedelta
from django.db import migrations

PUBLISHED_AT = date(2026, 11, 30)
TITLE = 'Tipos de contenedor desde Catálogos'


def create_news(apps, schema_editor):
    Novedad = apps.get_model('novedad', 'Novedad')
    Novedad.objects.create(
        titulo=TITLE,
        descripcion=(
            'Ahora podés agregar tus propios tipos de contenedor, con su abreviatura y si llevan vacío, '
            'para usarlos en los productos y en Vacíos.'
        ),
        fecha_publicacion=PUBLISHED_AT,
        vigente_hasta=PUBLISHED_AT + timedelta(days=15),
        pantalla_nombre='Tipos de contenedor',
        pantalla_url='/container-type',
    )


def delete_news(apps, schema_editor):
    Novedad = apps.get_model('novedad', 'Novedad')
    Novedad.objects.filter(titulo=TITLE, fecha_publicacion=PUBLISHED_AT).delete()


class Migration(migrations.Migration):
    dependencies = [('novedad', '0013_novedad_tipos_unidad')]
    operations = [migrations.RunPython(create_news, delete_news)]
