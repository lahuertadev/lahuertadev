import re
from django.db import migrations

# Valores al momento de esta migración (copia de core.text: las migraciones no importan
# constantes, ver backend-architecture.md).
# Conectores: en minúscula salvo al principio ("Tres de Febrero", "Lomas del Palomar").
CONNECTORS = {'de', 'del', 'y'}
# Departamento: "Dto.", "dpto" o "depto" se escriben "Dpto.".
DEPARTMENT = {'dto', 'dpto', 'depto'}
DEPARTMENT_ABBREVIATION = 'Dpto.'
TRAILING_PUNCTUATION = re.compile(r'^(.*?)([,;]*)$')

# Lo escrito a mano: en una dirección de Google solo el piso/depto.
MANUAL_FIELDS = ('calle', 'piso_depto', 'localidad', 'partido', 'provincia')
GOOGLE_FIELDS = ('piso_depto',)
FIELD_MAX_LENGTHS = {'calle': 150, 'piso_depto': 20, 'localidad': 100, 'partido': 100, 'provincia': 100}
FORMATTED_ADDRESS_MAX_LENGTH = 255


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


def format_address(values):
    '''
    Igual que cliente.serializers.format_address al momento de esta migración.
    '''
    street = ' '.join(part for part in (values.get('calle'), values.get('numero')) if part)
    parts = (street, values.get('localidad'), values.get('partido'), values.get('provincia'))
    return ', '.join(part for part in parts if part)


def normalize_address(address):
    '''
    Devuelve los campos a cambiar de una dirección ({campo: valor nuevo}). La dirección
    formateada se rearma solo si se había armado con las partes (direcciones escritas a mano).
    '''
    fields = GOOGLE_FIELDS if address.place_id else MANUAL_FIELDS
    before = {field: getattr(address, field) for field in ('calle', 'numero', 'localidad', 'partido', 'provincia')}
    changes = {}
    for field in fields:
        value = getattr(address, field)
        new_value = normalize_words(value)
        if new_value != value and len(new_value) <= FIELD_MAX_LENGTHS[field]:
            changes[field] = new_value
    if not address.place_id and address.direccion_formateada == format_address(before):
        formatted = format_address({**before, **changes})[:FORMATTED_ADDRESS_MAX_LENGTH]
        if formatted != address.direccion_formateada:
            changes['direccion_formateada'] = formatted
    return changes


def normalize_existing(apps, schema_editor):
    Direccion = apps.get_model('cliente', 'Direccion')
    for address in Direccion.objects.all():
        changes = normalize_address(address)
        if changes:
            for field, value in changes.items():
                setattr(address, field, value)
            address.save(update_fields=list(changes))


class Migration(migrations.Migration):

    dependencies = [
        ('cliente', '0011_direccion_referencia'),
    ]

    operations = [
        migrations.RunPython(normalize_existing, migrations.RunPython.noop),
    ]
