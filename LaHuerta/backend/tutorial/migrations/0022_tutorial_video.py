from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('tutorial', '0021_tutorial_facturacion_redondeo_precios'),
    ]

    operations = [
        migrations.AddField(
            model_name='tutorial',
            name='video',
            field=models.CharField(
                blank=True, max_length=200, null=True,
                help_text='Video del paso a paso (ruta del frontend, ej. /videos/novedades/facturar-remito.mp4). '
                          'Se genera con tools/news-videos.',
            ),
        ),
        migrations.AddField(
            model_name='tutorial',
            name='video_titulo',
            field=models.CharField(
                blank=True, max_length=80, null=True,
                help_text='Qué muestra el video, si no es el tutorial entero. Ej. Buscar la dirección con Google.',
            ),
        ),
    ]
