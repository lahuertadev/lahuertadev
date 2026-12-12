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


# ── 0012: conectores en minúscula y "Dpto." ──────────────────────────────────

connectors_migration = importlib.import_module('cliente.migrations.0012_direcciones_conectores_dpto')


def _address(**overrides):
    data = {
        'calle': 'Mitre 100', 'numero': None, 'piso_depto': None, 'localidad': 'Ramos Mejía',
        'partido': 'La Matanza', 'provincia': 'Buenos Aires', 'place_id': None,
        'direccion_formateada': 'Mitre 100, Ramos Mejía, La Matanza, Buenos Aires',
    }
    data.update(overrides)
    return SimpleNamespace(**data)


def test_normalize_words_conectores_y_departamento():
    assert connectors_migration.normalize_words('Tres De Febrero') == 'Tres de Febrero'
    assert connectors_migration.normalize_words('De La Serna 300') == 'De La Serna 300'
    assert connectors_migration.normalize_words('PB, Dto. 4') == 'PB, Dpto. 4'
    assert connectors_migration.normalize_words('Piso 12 Depto B') == 'Piso 12 Dpto. B'
    assert connectors_migration.normalize_words(None) is None


def test_normalize_address_escrita_a_mano_rearma_la_direccion_formateada():
    address = _address(
        calle='Av. De Mayo 301', localidad='Ciudad Jardin Lomas Del Palomar', partido='Tres De Febrero',
        direccion_formateada='Av. De Mayo 301, Ciudad Jardin Lomas Del Palomar, Tres De Febrero, Buenos Aires',
    )

    assert connectors_migration.normalize_address(address) == {
        'calle': 'Av. de Mayo 301',
        'localidad': 'Ciudad Jardin Lomas del Palomar',
        'partido': 'Tres de Febrero',
        'direccion_formateada': 'Av. de Mayo 301, Ciudad Jardin Lomas del Palomar, Tres de Febrero, Buenos Aires',
    }


def test_normalize_address_de_google_solo_toca_el_piso_depto():
    address = _address(
        calle='Avenida De Mayo', place_id='ChIJ', piso_depto='Dto. 4',
        direccion_formateada='Av. de Mayo 301, Ramos Mejía, Provincia de Buenos Aires',
    )

    assert connectors_migration.normalize_address(address) == {'piso_depto': 'Dpto. 4'}


def test_normalize_address_sin_cambios():
    assert connectors_migration.normalize_address(_address()) == {}


def test_normalize_address_no_rearma_una_direccion_formateada_que_no_salio_de_las_partes():
    address = _address(partido='Tres De Febrero', direccion_formateada='Mitre 100 (galpón del fondo)')

    assert connectors_migration.normalize_address(address) == {'partido': 'Tres de Febrero'}

