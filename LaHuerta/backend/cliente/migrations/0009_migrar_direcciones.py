from django.db import migrations

# Largos al momento de esta migración (las migraciones no importan constantes, ver backend-architecture.md).
STREET_MAX_LENGTH = 150
FORMATTED_ADDRESS_MAX_LENGTH = 255


def _fit(value, max_length, client_id, field):
    if value and len(value) > max_length:
        print(f"  [Cliente] id={client_id} {field} recortado a {max_length} caracteres: '{value}'.")
        return value[:max_length]
    return value


def _build_address(Direccion, client_id, street, district):
    '''
    Dirección con el domicilio y los nombres de Georef (el municipio pasa a partido).
    Sin place_id ni coordenadas: se completan al elegirla en el buscador.
    '''
    street = (street or '').strip()
    city = district.municipio
    province = city.provincia
    formatted = ', '.join(part for part in (street, district.nombre, city.nombre, province.nombre) if part)
    return Direccion.objects.create(
        calle=_fit(street, STREET_MAX_LENGTH, client_id, 'calle'),
        localidad=district.nombre,
        partido=city.nombre,
        provincia=province.nombre,
        direccion_formateada=_fit(formatted, FORMATTED_ADDRESS_MAX_LENGTH, client_id, 'direccion_formateada'),
    )


def migrate_addresses(apps, schema_editor):
    Cliente = apps.get_model('cliente', 'Cliente')
    Direccion = apps.get_model('cliente', 'Direccion')
    clients = Cliente.objects.select_related(
        'localidad__municipio__provincia', 'localidad_entrega__municipio__provincia',
    )
    for client in clients:
        client.direccion = _build_address(Direccion, client.id, client.domicilio, client.localidad)
        if client.localidad_entrega_id:
            client.direccion_entrega = _build_address(
                Direccion, client.id, client.domicilio_entrega, client.localidad_entrega,
            )
        client.save(update_fields=['direccion', 'direccion_entrega'])


class Migration(migrations.Migration):
    '''
    DEV-162, paso 2 de 3: pasa domicilio y localidad de cada cliente a su Direccion.
    Irreversible: después se borran las tablas de Georef. Para volver atrás, restaurar el backup.
    '''

    dependencies = [
        ('cliente', '0008_direccion'),
        ('localidad', '0001_initial'),
        ('municipio', '0001_initial'),
        ('provincia', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(migrate_addresses),
    ]
