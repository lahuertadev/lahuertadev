from django.db import migrations


class Migration(migrations.Migration):
    '''
    DEV-162: borra la tabla municipio (datos de Georef), reemplazada por cliente.Direccion.
    '''

    dependencies = [
        ('municipio', '0001_initial'),
        ('localidad', '0002_delete_localidad'),
    ]

    operations = [
        # Sin reversa a propósito: frena cualquier intento de volver atrás (ver cliente 0009).
        migrations.RunPython(migrations.RunPython.noop),
        migrations.DeleteModel(name='Municipio'),
    ]
