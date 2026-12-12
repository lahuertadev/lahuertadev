import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    '''
    DEV-162, paso 3 de 3: direccion pasa a obligatoria y se quitan domicilio y localidad.
    '''

    dependencies = [
        ('cliente', '0009_migrar_direcciones'),
    ]

    operations = [
        migrations.AlterField(
            model_name='cliente',
            name='direccion',
            field=models.OneToOneField(on_delete=django.db.models.deletion.PROTECT, related_name='+', to='cliente.direccion'),
        ),
        migrations.RemoveField(
            model_name='cliente',
            name='domicilio',
        ),
        migrations.RemoveField(
            model_name='cliente',
            name='localidad',
        ),
        migrations.RemoveField(
            model_name='cliente',
            name='domicilio_entrega',
        ),
        migrations.RemoveField(
            model_name='cliente',
            name='localidad_entrega',
        ),
    ]
