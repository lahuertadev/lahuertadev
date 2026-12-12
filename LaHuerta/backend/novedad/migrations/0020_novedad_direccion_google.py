from datetime import date, timedelta
from django.db import migrations

PUBLISHED_AT = date(2026, 12, 12)
TITLE = 'Buscar la dirección del cliente con Google Maps'


def create_news(apps, schema_editor):
    Novedad = apps.get_model('novedad', 'Novedad')
    Tutorial = apps.get_model('tutorial', 'Tutorial')
    Novedad.objects.create(
        titulo=TITLE,
        descripcion=(
            'Al cargar o editar un cliente, escribí la calle y el número y elegí la dirección entre las sugerencias de Google: '
            'la localidad, la provincia y el mapa se completan solos. Si no aparece, se puede cargar a mano.'
        ),
        fecha_publicacion=PUBLISHED_AT,
        vigente_hasta=PUBLISHED_AT + timedelta(days=45),
        pantalla_nombre='Clientes',
        pantalla_url='/client/create',
        tutorial=Tutorial.objects.filter(clave='clients').first(),
    )


def delete_news(apps, schema_editor):
    Novedad = apps.get_model('novedad', 'Novedad')
    Novedad.objects.filter(titulo=TITLE, fecha_publicacion=PUBLISHED_AT).delete()


class Migration(migrations.Migration):
    dependencies = [
        ('novedad', '0019_novedad_compra_solo_total'),
        ('tutorial', '0019_tutorial_clientes_direccion_google'),
    ]
    operations = [migrations.RunPython(create_news, delete_news)]
