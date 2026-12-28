from datetime import date
from django.db import migrations

# DEV-166: videos del paso a paso de las novedades vigentes cuyo flujo no alcanza con el texto.
# Los archivos están en frontend/lahuertafrontend/public/videos/novedades/ y se generan con
# tools/news-videos (un escenario por video).

VIDEOS = [
    ('Un pago para varias compras de un proveedor', date(2026, 11, 20), '/videos/novedades/pago-varias-compras.mp4'),
    ('Buscar la dirección del cliente con Google Maps', date(2026, 12, 12), '/videos/novedades/direccion-google.mp4'),
    ('Auditoría: quién hizo cada cambio y cuándo', date(2026, 12, 27), '/videos/novedades/auditoria.mp4'),
]


def add_videos(apps, schema_editor):
    Novedad = apps.get_model('novedad', 'Novedad')
    for title, published_at, video in VIDEOS:
        Novedad.objects.filter(titulo=title, fecha_publicacion=published_at).update(video=video)


def remove_videos(apps, schema_editor):
    Novedad = apps.get_model('novedad', 'Novedad')
    for title, published_at, _ in VIDEOS:
        Novedad.objects.filter(titulo=title, fecha_publicacion=published_at).update(video=None)


class Migration(migrations.Migration):

    dependencies = [
        ('novedad', '0026_novedad_video_facturar_remito'),
    ]

    operations = [
        migrations.RunPython(add_videos, remove_videos),
    ]
