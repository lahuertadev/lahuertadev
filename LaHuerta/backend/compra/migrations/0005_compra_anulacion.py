from django.db import migrations, models


class Migration(migrations.Migration):
    '''
    DEV-159: una compra no se elimina, se anula. estado_compra indica si está vigente o anulada
    (las que ya existen quedan vigentes), y fecha_anulacion y motivo_anulacion guardan cuándo y
    por qué se anuló.
    '''

    dependencies = [
        ('compra', '0004_proveedor_protect'),
    ]

    operations = [
        migrations.AddField(
            model_name='compra',
            name='estado_compra',
            field=models.CharField(
                choices=[('VIGENTE', 'Vigente'), ('ANULADA', 'Anulada')],
                default='VIGENTE',
                max_length=8,
            ),
        ),
        migrations.AddField(
            model_name='compra',
            name='fecha_anulacion',
            field=models.DateField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='compra',
            name='motivo_anulacion',
            field=models.CharField(blank=True, max_length=200, null=True),
        ),
    ]
