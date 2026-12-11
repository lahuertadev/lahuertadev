import importlib
from types import SimpleNamespace

migration = importlib.import_module('cliente.migrations.0009_migrar_direcciones')


class FakeAddressModel:
    '''
    Hace de Direccion en la migración: devuelve lo que se le pide crear.
    '''
    objects = SimpleNamespace(create=lambda **data: data)


def _district(name='Ramos Mejía', city='La Matanza', province='Buenos Aires'):
    return SimpleNamespace(
        nombre=name,
        municipio=SimpleNamespace(nombre=city, provincia=SimpleNamespace(nombre=province)),
    )


def test_build_address_pasa_el_domicilio_y_los_nombres_de_georef():
    address = migration._build_address(FakeAddressModel, 1, ' Av. De Mayo 700 ', _district())

    assert address == {
        'calle': 'Av. De Mayo 700',
        'localidad': 'Ramos Mejía',
        'partido': 'La Matanza',
        'provincia': 'Buenos Aires',
        'direccion_formateada': 'Av. De Mayo 700, Ramos Mejía, La Matanza, Buenos Aires',
    }


def test_build_address_sin_domicilio():
    address = migration._build_address(FakeAddressModel, 1, None, _district())

    assert address['calle'] == ''
    assert address['direccion_formateada'] == 'Ramos Mejía, La Matanza, Buenos Aires'


def test_build_address_recorta_lo_que_no_entra():
    street = 'Calle ' + 'x' * 194  # 200 caracteres, el máximo del domicilio viejo

    address = migration._build_address(FakeAddressModel, 1, street, _district())

    assert len(address['calle']) == migration.STREET_MAX_LENGTH
    assert len(address['direccion_formateada']) <= migration.FORMATTED_ADDRESS_MAX_LENGTH
