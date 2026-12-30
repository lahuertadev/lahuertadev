from datetime import date, timedelta
from django.db import migrations

PUBLISHED_AT = date(2026, 12, 30)
TITLE = 'Última conexión de cada usuario'


def create_news(apps, schema_editor):
    Novedad = apps.get_model('novedad', 'Novedad')
    Novedad.objects.create(
        titulo=TITLE,
        descripcion=(
            'En Usuarios se ve cuándo inició sesión cada usuario por última vez, por ejemplo "hace 3 horas". '
            'Pasando el mouse se ve la fecha y hora exacta.'
        ),
        fecha_publicacion=PUBLISHED_AT,
        vigente_hasta=PUBLISHED_AT + timedelta(days=15),
        pantalla_nombre='Usuarios',
        pantalla_url='/user',
        rol_destino='superuser',
    )


def delete_news(apps, schema_editor):
    Novedad = apps.get_model('novedad', 'Novedad')
    Novedad.objects.filter(titulo=TITLE, fecha_publicacion=PUBLISHED_AT).delete()


class Migration(migrations.Migration):
    dependencies = [('novedad', '0027_novedad_videos')]
    operations = [migrations.RunPython(create_news, delete_news)]
