from django.db import migrations


class Migration(migrations.Migration):
    '''
    DEV-162: borra la tabla provincia (datos de Georef), reemplazada por cliente.Direccion.
    '''

    dependencies = [
        ('provincia', '0001_initial'),
        ('municipio', '0002_delete_municipio'),
    ]

    operations = [
        # Sin reversa a propósito: frena cualquier intento de volver atrás (ver cliente 0009).
        migrations.RunPython(migrations.RunPython.noop),
        migrations.DeleteModel(name='Provincia'),
    ]
