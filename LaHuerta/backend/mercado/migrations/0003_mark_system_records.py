from django.db import migrations

SYSTEM_DESCRIPTIONS = [
    "Central",
    "3 de Febrero",
]


def mark_system_records(apps, schema_editor):
    Mercado = apps.get_model('mercado', 'Mercado')
    Mercado.objects.filter(descripcion__in=SYSTEM_DESCRIPTIONS).update(is_system=True)


def reverse_mark_system_records(apps, schema_editor):
    Mercado = apps.get_model('mercado', 'Mercado')
    Mercado.objects.filter(descripcion__in=SYSTEM_DESCRIPTIONS).update(is_system=False)


class Migration(migrations.Migration):

    dependencies = [
        ('mercado', '0002_mercado_is_system'),
    ]

    operations = [
        migrations.RunPython(mark_system_records, reverse_mark_system_records),
    ]
