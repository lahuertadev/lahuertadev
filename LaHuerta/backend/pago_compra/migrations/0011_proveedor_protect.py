import django.db.models.deletion
from django.db import migrations, models

# DEV-153: un proveedor con compras, pagos o movimientos de vacíos no se puede eliminar;
# la base ya no los borra en cascada.


class Migration(migrations.Migration):

    dependencies = [
        ('pago_compra', '0010_remove_pagocompra_cheques_propios'),
        ('proveedor', '0006_mercado_protect'),
    ]

    operations = [
        migrations.AlterField(
            model_name='pagocompra',
            name='proveedor',
            field=models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='proveedor.proveedor'),
        ),
    ]
