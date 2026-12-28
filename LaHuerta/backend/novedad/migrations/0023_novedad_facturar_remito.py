from datetime import date, timedelta
from django.db import migrations

PUBLISHED_AT = date(2026, 12, 26)
TITLE = 'Facturar el remito del día sin duplicar la deuda'


def create_news(apps, schema_editor):
    Novedad = apps.get_model('novedad', 'Novedad')
    Tutorial = apps.get_model('tutorial', 'Tutorial')
    Novedad.objects.create(
        titulo=TITLE,
        descripcion=(
            'Al hacer una factura podés elegir el remito del día del cliente: se cargan sus productos para que '
            'corrijas faltantes o devoluciones, y la factura reemplaza al remito en la cuenta corriente. '
            'Un remito ya facturado no se puede editar ni eliminar.'
        ),
        fecha_publicacion=PUBLISHED_AT,
        vigente_hasta=PUBLISHED_AT + timedelta(days=45),
        pantalla_nombre='Facturación',
        pantalla_url='/bill/',
        tutorial=Tutorial.objects.filter(clave='bills-delivery-note').first(),
    )


def delete_news(apps, schema_editor):
    Novedad = apps.get_model('novedad', 'Novedad')
    Novedad.objects.filter(titulo=TITLE, fecha_publicacion=PUBLISHED_AT).delete()


class Migration(migrations.Migration):
    dependencies = [
        ('novedad', '0022_novedad_copias_impresion'),
        ('tutorial', '0020_tutorial_facturacion_remito_a_facturar'),
    ]
    operations = [migrations.RunPython(create_news, delete_news)]
