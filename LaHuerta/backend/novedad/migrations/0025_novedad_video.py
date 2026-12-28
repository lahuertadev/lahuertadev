from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('novedad', '0024_novedad_redondeo_precios'),
    ]

    operations = [
        migrations.AddField(
            model_name='novedad',
            name='video',
            field=models.CharField(
                blank=True, max_length=200, null=True,
                help_text='Video del paso a paso (ruta del frontend, ej. /videos/novedades/facturar-remito.mp4). '
                          'Se genera con tools/news-videos.',
            ),
        ),
    ]
