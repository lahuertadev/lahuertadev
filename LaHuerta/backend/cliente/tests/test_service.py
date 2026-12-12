from unittest.mock import Mock

from cliente.service import ClientAddressService
from core.tests.mocks import mock_address, mock_client


def _make_service():
    repository = Mock()
    repository.create_address.side_effect = lambda data: mock_address(**data)
    repository.modify_address.side_effect = lambda address, data: address
    return ClientAddressService(address_repository=repository), repository


BILLING = {'calle': 'Avenida Rivadavia', 'localidad': 'Ramos Mejía', 'provincia': 'Buenos Aires'}
DELIVERY = {'calle': 'Avenida Corrientes', 'localidad': 'Balvanera', 'provincia': 'CABA'}


def test_save_addresses_crea_las_de_un_cliente_nuevo():
    service, repository = _make_service()

    data, unused = service.save_addresses({'razon_social': 'X', 'direccion': BILLING, 'direccion_entrega': DELIVERY})

    assert repository.create_address.call_count == 2
    assert data['direccion'].calle == 'Avenida Rivadavia'
    assert data['direccion_entrega'].calle == 'Avenida Corrientes'
    assert data['razon_social'] == 'X'
    assert unused == []


def test_save_addresses_sin_entrega_no_la_crea():
    service, repository = _make_service()

    data, unused = service.save_addresses({'direccion': BILLING, 'direccion_entrega': None})

    repository.create_address.assert_called_once_with(BILLING)
    assert data['direccion_entrega'] is None
    assert unused == []


def test_save_addresses_modifica_las_que_el_cliente_ya_tiene():
    service, repository = _make_service()
    billing_address = mock_address()
    delivery_address = mock_address()
    client = mock_client(direccion=billing_address, direccion_entrega=delivery_address)

    data, unused = service.save_addresses({'direccion': BILLING, 'direccion_entrega': DELIVERY}, client)

    repository.create_address.assert_not_called()
    repository.modify_address.assert_any_call(billing_address, BILLING)
    repository.modify_address.assert_any_call(delivery_address, DELIVERY)
    assert data['direccion'] is billing_address
    assert data['direccion_entrega'] is delivery_address
    assert unused == []


def test_save_addresses_crea_la_entrega_si_el_cliente_no_tenia():
    service, repository = _make_service()
    client = mock_client(direccion_entrega=None)

    data, unused = service.save_addresses({'direccion_entrega': DELIVERY}, client)

    repository.create_address.assert_called_once_with(DELIVERY)
    assert data['direccion_entrega'].calle == 'Avenida Corrientes'
    assert unused == []


def test_save_addresses_quitar_la_entrega_la_devuelve_para_eliminar():
    service, repository = _make_service()
    delivery_address = mock_address()
    client = mock_client(direccion_entrega=delivery_address)

    data, unused = service.save_addresses({'direccion_entrega': None}, client)

    assert data['direccion_entrega'] is None
    assert unused == [delivery_address]
    repository.delete_address.assert_not_called()


def test_save_addresses_sin_direcciones_no_las_toca():
    service, repository = _make_service()
    client = mock_client()

    data, unused = service.save_addresses({'nombre_fantasia': 'Otro'}, client)

    assert data == {'nombre_fantasia': 'Otro'}
    assert unused == []
    repository.create_address.assert_not_called()
    repository.modify_address.assert_not_called()


def test_save_addresses_no_modifica_el_diccionario_recibido():
    service, _ = _make_service()
    received = {'direccion': BILLING}

    service.save_addresses(received)

    assert received == {'direccion': BILLING}


def test_delete_addresses_elimina_cada_una():
    service, repository = _make_service()
    addresses = [mock_address(), mock_address()]

    service.delete_addresses(addresses)

    assert [call.args[0] for call in repository.delete_address.call_args_list] == addresses
