from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('mercado', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='mercado',
            name='is_system',
            field=models.BooleanField(default=False),
        ),
    ]
