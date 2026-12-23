from datetime import date, timedelta
from django.db import migrations

PUBLISHED_AT = date(2026, 12, 23)
TITLE = 'Auditoría: quién hizo cada cambio y cuándo'


def create_news(apps, schema_editor):
    Novedad = apps.get_model('novedad', 'Novedad')
    Novedad.objects.create(
        titulo=TITLE,
        descripcion=(
            'En Auditoría ves quién cargó, modificó, anuló o borró cada pago, cheque, compra, factura, gasto, '
            'cliente y proveedor, y cuándo. Filtrá por fecha, usuario, sección o tipo, y tocá un cambio para ver '
            'qué valores cambiaron.'
        ),
        fecha_publicacion=PUBLISHED_AT,
        vigente_hasta=PUBLISHED_AT + timedelta(days=45),
        pantalla_nombre='Auditoría',
        pantalla_url='/audit',
        rol_destino='superuser',
    )


def delete_news(apps, schema_editor):
    Novedad = apps.get_model('novedad', 'Novedad')
    Novedad.objects.filter(titulo=TITLE, fecha_publicacion=PUBLISHED_AT).delete()


class Migration(migrations.Migration):
    dependencies = [('novedad', '0020_novedad_direccion_google')]
    operations = [migrations.RunPython(create_news, delete_news)]
