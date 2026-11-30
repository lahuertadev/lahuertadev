from django.db import migrations

SYSTEM_DESCRIPTIONS = [
    "Transporte",
    "Combustible",
    "Mantenimiento",
    "Sueldos",
    "Servicios",
    "Alquiler",
    "Impuestos",
    "Insumos",
    "Reparaciones",
    "Gastos Administrativos",
]


def mark_system_records(apps, schema_editor):
    TipoGasto = apps.get_model('tipo_gasto', 'TipoGasto')
    TipoGasto.objects.filter(descripcion__in=SYSTEM_DESCRIPTIONS).update(is_system=True)


def reverse_mark_system_records(apps, schema_editor):
    TipoGasto = apps.get_model('tipo_gasto', 'TipoGasto')
    TipoGasto.objects.filter(descripcion__in=SYSTEM_DESCRIPTIONS).update(is_system=False)


class Migration(migrations.Migration):

    dependencies = [
        ('tipo_gasto', '0002_tipogasto_is_system'),
    ]

    operations = [
        migrations.RunPython(mark_system_records, reverse_mark_system_records),
    ]
