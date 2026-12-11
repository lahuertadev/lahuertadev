import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    '''
    DEV-162, paso 1 de 3: tabla direccion y las FK del cliente, opcionales hasta migrar los datos.
    '''

    dependencies = [
        ('cliente', '0007_remove_telefono'),
    ]

    operations = [
        migrations.CreateModel(
            name='Direccion',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('calle', models.CharField(blank=True, max_length=150)),
                ('numero', models.CharField(blank=True, max_length=10, null=True)),
                ('piso_depto', models.CharField(blank=True, max_length=60, null=True)),
                ('localidad', models.CharField(max_length=100)),
                ('partido', models.CharField(blank=True, max_length=100, null=True)),
                ('provincia', models.CharField(max_length=100)),
                ('codigo_postal', models.CharField(blank=True, max_length=10, null=True)),
                ('direccion_formateada', models.CharField(max_length=255)),
                ('place_id', models.CharField(blank=True, max_length=255, null=True)),
                ('latitud', models.DecimalField(blank=True, decimal_places=6, max_digits=9, null=True)),
                ('longitud', models.DecimalField(blank=True, decimal_places=6, max_digits=9, null=True)),
            ],
            options={
                'db_table': 'direccion',
            },
        ),
        migrations.AddField(
            model_name='cliente',
            name='direccion',
            field=models.OneToOneField(null=True, on_delete=django.db.models.deletion.PROTECT, related_name='+', to='cliente.direccion'),
        ),
        migrations.AddField(
            model_name='cliente',
            name='direccion_entrega',
            field=models.OneToOneField(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='+', to='cliente.direccion'),
        ),
    ]
