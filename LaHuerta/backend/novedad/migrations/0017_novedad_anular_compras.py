from datetime import date, timedelta
from django.db import migrations

PUBLISHED_AT = date(2026, 12, 10)
TITLE = 'Las compras ahora se anulan en lugar de eliminarse'


def create_news(apps, schema_editor):
    Novedad = apps.get_model('novedad', 'Novedad')
    Tutorial = apps.get_model('tutorial', 'Tutorial')
    Novedad.objects.create(
        titulo=TITLE,
        descripcion=(
            'Una compra cargada por error ya no se elimina: se anula con un motivo y queda como registro. '
            'Su deuda se descuenta de la cuenta corriente del proveedor, y lo que le aplicaban sus pagos '
            'queda a cuenta, sin tener que editar cada pago.'
        ),
        fecha_publicacion=PUBLISHED_AT,
        vigente_hasta=PUBLISHED_AT + timedelta(days=45),
        pantalla_nombre='Compras',
        pantalla_url='/buy',
        tutorial=Tutorial.objects.filter(clave='purchases').first(),
    )


def delete_news(apps, schema_editor):
    Novedad = apps.get_model('novedad', 'Novedad')
    Novedad.objects.filter(titulo=TITLE, fecha_publicacion=PUBLISHED_AT).delete()


class Migration(migrations.Migration):
    dependencies = [
        ('novedad', '0016_novedad_eliminar_proveedores'),
        ('tutorial', '0015_tutorial_compras_anular'),
    ]
    operations = [migrations.RunPython(create_news, delete_news)]
