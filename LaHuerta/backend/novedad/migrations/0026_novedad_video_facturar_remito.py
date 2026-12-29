from datetime import date
from django.db import migrations

# DEV-166: video del paso a paso de la novedad de DEV-165. El archivo está en
# frontend/lahuertafrontend/public/videos/novedades/ y se genera con tools/news-videos.

TITLE = 'Facturar el remito del día sin duplicar la deuda'
PUBLISHED_AT = date(2026, 12, 27)
VIDEO = '/videos/novedades/facturar-remito.mp4'


def add_video(apps, schema_editor):
    Novedad = apps.get_model('novedad', 'Novedad')
    Novedad.objects.filter(titulo=TITLE, fecha_publicacion=PUBLISHED_AT).update(video=VIDEO)


def remove_video(apps, schema_editor):
    Novedad = apps.get_model('novedad', 'Novedad')
    Novedad.objects.filter(titulo=TITLE, fecha_publicacion=PUBLISHED_AT).update(video=None)


class Migration(migrations.Migration):

    dependencies = [
        ('novedad', '0025_novedad_video'),
    ]

    operations = [
        migrations.RunPython(add_video, remove_video),
    ]
