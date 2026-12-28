from django.db import migrations

# DEV-166: los videos del paso a paso también se ven desde la tarjeta del tutorial, así no se
# pierden cuando la novedad vence o el usuario la marca como vista. Son los mismos archivos que
# usan las novedades (frontend/lahuertafrontend/public/videos/novedades/, tools/news-videos).
# video_titulo: qué muestra el video cuando es solo una parte del tutorial.

VIDEOS = [
    ('bills-delivery-note', '/videos/novedades/facturar-remito.mp4', None),
    ('purchase-payments', '/videos/novedades/pago-varias-compras.mp4', 'Un pago para varias compras'),
    ('clients', '/videos/novedades/direccion-google.mp4', 'Buscar la dirección con Google'),
]


def add_videos(apps, schema_editor):
    Tutorial = apps.get_model('tutorial', 'Tutorial')
    for key, video, video_title in VIDEOS:
        Tutorial.objects.filter(clave=key).update(video=video, video_titulo=video_title)


def remove_videos(apps, schema_editor):
    Tutorial = apps.get_model('tutorial', 'Tutorial')
    Tutorial.objects.filter(clave__in=[key for key, _, _ in VIDEOS]).update(video=None, video_titulo=None)


class Migration(migrations.Migration):

    dependencies = [
        ('tutorial', '0022_tutorial_video'),
    ]

    operations = [
        migrations.RunPython(add_videos, remove_videos),
    ]
