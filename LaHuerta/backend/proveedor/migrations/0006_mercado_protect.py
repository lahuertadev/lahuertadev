import django.db.models.deletion
from django.db import migrations, models

# DEV-160: eliminar un mercado ya no borra sus proveedores (ni sus compras y pagos) en cascada.


class Migration(migrations.Migration):

    dependencies = [
        ('proveedor', '0005_remove_telefono'),
        ('mercado', '0001_initial'),
    ]

    operations = [
        migrations.AlterField(
            model_name='proveedor',
            name='mercado',
            field=models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='mercado.mercado'),
        ),
    ]
