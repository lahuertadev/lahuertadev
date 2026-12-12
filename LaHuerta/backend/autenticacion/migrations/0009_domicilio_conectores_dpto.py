import re
from django.db import migrations

# Valores al momento de esta migración (copia de core.text: las migraciones no importan
# constantes, ver backend-architecture.md).
# Conectores: en minúscula salvo al principio ("Av. de Mayo").
CONNECTORS = {'de', 'del', 'y'}
# Departamento: "Dto.", "dpto" o "depto" se escriben "Dpto.".
DEPARTMENT = {'dto', 'dpto', 'depto'}
DEPARTMENT_ABBREVIATION = 'Dpto.'
TRAILING_PUNCTUATION = re.compile(r'^(.*?)([,;]*)$')
ADDRESS_MAX_LENGTH = 255


def normalize_words(value):
    if not value:
        return value
    words = []
    for index, word in enumerate(value.split()):
        body, punctuation = TRAILING_PUNCTUATION.match(word).groups()
        if body.lower().replace('.', '') in DEPARTMENT:
            words.append(DEPARTMENT_ABBREVIATION + punctuation)
        elif index > 0 and body.lower() in CONNECTORS:
            words.append(word.lower())
        else:
            words.append(word)
    return ' '.join(words)


def normalize_existing(apps, schema_editor):
    Usuario = apps.get_model('autenticacion', 'Usuario')
    for user in Usuario.objects.exclude(address__isnull=True).exclude(address=''):
        new_address = normalize_words(user.address)
        if new_address != user.address and len(new_address) <= ADDRESS_MAX_LENGTH:
            user.address = new_address
            user.save(update_fields=['address'])


class Migration(migrations.Migration):

    dependencies = [
        ('autenticacion', '0008_abreviaturas_direcciones'),
    ]

    operations = [
        migrations.RunPython(normalize_existing, migrations.RunPython.noop),
    ]
