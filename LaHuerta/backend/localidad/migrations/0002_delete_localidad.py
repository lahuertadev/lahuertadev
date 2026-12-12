from django.db import migrations


class Migration(migrations.Migration):
    '''
    DEV-162: borra la tabla localidad (datos de Georef), reemplazada por cliente.Direccion.
    '''

    dependencies = [
        ('localidad', '0001_initial'),
        ('cliente', '0010_quitar_localidad'),
    ]

    operations = [
        # Sin reversa a propósito: frena cualquier intento de volver atrás (ver cliente 0009).
        migrations.RunPython(migrations.RunPython.noop),
        migrations.DeleteModel(name='Localidad'),
    ]
