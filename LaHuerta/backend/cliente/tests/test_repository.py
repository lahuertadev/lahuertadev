import pytest
from decimal import Decimal

from cliente.models import Cliente, Direccion
from cliente.repositories import AddressRepository, ClientRepository
from contacto.models import Contacto
from core.tests.factories import make_address, make_client, make_contact, make_vat_condition


@pytest.mark.django_db
class TestClientRepository:
    def setup_method(self):
        self.repository = ClientRepository()
        self.condicion_iva = make_vat_condition(descripcion='RI')

    def _make_client(self, cuit='20123456789', razon_social='Cliente Test SA', cuenta_corriente=Decimal('0.00')):
        return make_client(
            cuit=cuit,
            razon_social=razon_social,
            cuenta_corriente=cuenta_corriente,
            condicion_IVA=self.condicion_iva,
        )

    # ── GET ALL ─────────────────────────────────────────────────────────────────

    def test_get_all_empty(self):
        result = self.repository.get_all_clients()
        assert result.count() == 0

    def test_get_all_returns_all(self):
        self._make_client(cuit='20111111111', razon_social='Cliente A')
        self._make_client(cuit='20222222222', razon_social='Cliente B')
        assert self.repository.get_all_clients().count() == 2

    def test_get_all_filter_by_cuit(self):
        self._make_client(cuit='20111111111', razon_social='Cliente A')
        self._make_client(cuit='20222222222', razon_social='Cliente B')
        result = self.repository.get_all_clients(cuit='111')
        assert result.count() == 1
        assert result.first().cuit == '20111111111'

    def test_get_all_filter_by_search_query_razon_social(self):
        self._make_client(cuit='20111111111', razon_social='Distribuidora Norte')
        self._make_client(cuit='20222222222', razon_social='Almacén Sur')
        result = self.repository.get_all_clients(searchQuery='Norte')
        assert result.count() == 1
        assert result.first().razon_social == 'Distribuidora Norte'

    def test_get_all_filter_by_search_query_nombre_fantasia(self):
        cliente = self._make_client(cuit='20111111111', razon_social='Empresa X')
        cliente.nombre_fantasia = 'El Rincón'
        cliente.save()
        self._make_client(cuit='20222222222', razon_social='Empresa Y')
        result = self.repository.get_all_clients(searchQuery='Rincón')
        assert result.count() == 1

    def test_get_all_filter_by_state(self):
        active = self._make_client(cuit='20111111111', razon_social='Cliente A')
        inactive = self._make_client(cuit='20222222222', razon_social='Cliente B')
        inactive.estado = False
        inactive.save()
        assert list(self.repository.get_all_clients(state='ACTIVO')) == [active]
        assert list(self.repository.get_all_clients(state='INACTIVO')) == [inactive]
        assert self.repository.get_all_clients(state=None).count() == 2

    def test_get_all_filter_by_address(self):
        in_ramos = self._make_client(cuit='20111111111', razon_social='Cliente A')
        in_ramos.direccion = make_address(
            localidad='Ramos Mejía', partido='La Matanza', direccion_formateada='Av. De Mayo 700, Ramos Mejía',
        )
        in_ramos.save()
        in_moron = self._make_client(cuit='20222222222', razon_social='Cliente B')
        in_moron.direccion = make_address(
            localidad='Morón', partido='Morón', direccion_formateada='Belgrano 450, Morón',
        )
        in_moron.save()
        assert list(self.repository.get_all_clients(address='de mayo')) == [in_ramos]
        assert list(self.repository.get_all_clients(address='matanza')) == [in_ramos]
        assert list(self.repository.get_all_clients(address='Morón')) == [in_moron]

    # ── GET BY ID ────────────────────────────────────────────────────────────────

    def test_get_client_by_id_ok(self):
        client = self._make_client()
        result = self.repository.get_client_by_id(client.id)
        assert result is not None
        assert result.id == client.id

    def test_get_client_by_id_not_found_returns_none(self):
        result = self.repository.get_client_by_id(9999)
        assert result is None

    # ── GET BY CUIT ──────────────────────────────────────────────────────────────

    def test_get_client_by_cuit_ok(self):
        client = self._make_client(cuit='20111111111')
        result = self.repository.get_client_by_cuit('20111111111')
        assert result is not None
        assert result.id == client.id

    def test_get_client_by_cuit_not_found_returns_none(self):
        result = self.repository.get_client_by_cuit('99999999999')
        assert result is None

    # ── CREATE ───────────────────────────────────────────────────────────────────

    def test_create_client_persiste_en_db(self):
        client = self.repository.create_client({
            'cuit': '20123456789',
            'razon_social': 'Nuevo Cliente SA',
            'cuenta_corriente': Decimal('5000.00'),
            'direccion': make_address(),
            'condicion_IVA': self.condicion_iva,
        })
        assert client.id is not None
        assert client.razon_social == 'Nuevo Cliente SA'
        assert client.cuenta_corriente == Decimal('5000.00')

    def test_create_client_con_saldo_inicial(self):
        client = self.repository.create_client({
            'cuit': '20123456789',
            'razon_social': 'Cliente Con Saldo',
            'cuenta_corriente': Decimal('75000.50'),
            'direccion': make_address(),
            'condicion_IVA': self.condicion_iva,
        })
        assert client.cuenta_corriente == Decimal('75000.50')

    def test_create_client_con_direccion_de_entrega(self):
        billing_address = make_address()
        delivery_address = make_address(calle='Av. Corrientes', numero='1234')
        client = self.repository.create_client({
            'cuit': '20123456789',
            'razon_social': 'Cliente Con Entrega',
            'cuenta_corriente': Decimal('0.00'),
            'condicion_IVA': self.condicion_iva,
            'direccion': billing_address,
            'direccion_entrega': delivery_address,
        })
        client.refresh_from_db()
        assert client.direccion == billing_address
        assert client.direccion_entrega == delivery_address

    def test_create_client_sin_direccion_de_entrega(self):
        client = self._make_client()
        client.refresh_from_db()
        assert client.direccion_entrega is None

    # ── MODIFY ───────────────────────────────────────────────────────────────────

    def test_modify_client_actualiza_campos(self):
        client = self._make_client()
        self.repository.modify_client(client, {'razon_social': 'Nombre Actualizado'})
        client.refresh_from_db()
        assert client.razon_social == 'Nombre Actualizado'

    def test_modify_client_actualiza_cuenta_corriente(self):
        client = self._make_client(cuenta_corriente=Decimal('0.00'))
        self.repository.modify_client(client, {'cuenta_corriente': Decimal('120000.00')})
        client.refresh_from_db()
        assert client.cuenta_corriente == Decimal('120000.00')

    def test_modify_client_acepta_saldo_negativo(self):
        client = self._make_client(cuenta_corriente=Decimal('0.00'))
        self.repository.modify_client(client, {'cuenta_corriente': Decimal('-5000.00')})
        client.refresh_from_db()
        assert client.cuenta_corriente == Decimal('-5000.00')

    def test_modify_client_agrega_direccion_de_entrega(self):
        client = self._make_client()
        delivery_address = make_address(calle='Thames', numero='500')
        self.repository.modify_client(client, {'direccion_entrega': delivery_address})
        client.refresh_from_db()
        assert client.direccion_entrega == delivery_address

    def test_modify_client_quita_direccion_de_entrega(self):
        client = self._make_client()
        client.direccion_entrega = make_address(calle='Thames', numero='500')
        client.save()
        self.repository.modify_client(client, {'direccion_entrega': None})
        client.refresh_from_db()
        assert client.direccion_entrega is None

    # ── DELETE ───────────────────────────────────────────────────────────────────

    def test_delete_client_elimina_de_db(self):
        client = self._make_client()
        client_id = client.id
        self.repository.delete_client(client)
        assert Cliente.objects.filter(id=client_id).count() == 0

    def test_delete_client_elimina_sus_direcciones(self):
        client = self._make_client()
        client.direccion_entrega = make_address()
        client.save()
        other_client = self._make_client(cuit='20222222222', razon_social='Otro Cliente')
        self.repository.delete_client(client)
        assert list(Direccion.objects.all()) == [other_client.direccion]

    def test_delete_client_elimina_sus_contactos(self):
        client = self._make_client()
        make_contact(cliente=client, numero='1155551234')
        self.repository.delete_client(client)
        assert Contacto.objects.count() == 0

    # ── CONTACTOS ────────────────────────────────────────────────────────────────

    def test_get_all_incluye_contactos(self):
        client = self._make_client()
        make_contact(cliente=client, numero='1155551234', descripcion='Pagos')
        result = list(self.repository.get_all_clients())
        assert [contact.numero for contact in result[0].contactos.all()] == ['1155551234']

    # ── UPDATE BALANCE ───────────────────────────────────────────────────────────

    def test_update_balance_persiste_cambio(self):
        client = self._make_client(cuenta_corriente=Decimal('1000.00'))
        client.cuenta_corriente = Decimal('3000.00')
        self.repository.update_balance(client)
        client.refresh_from_db()
        assert client.cuenta_corriente == Decimal('3000.00')


@pytest.mark.django_db
class TestAddressRepository:
    def setup_method(self):
        self.repository = AddressRepository()

    def test_create_address_persiste_en_db(self):
        address = self.repository.create_address({
            'calle': 'Avenida Rivadavia',
            'numero': '14500',
            'localidad': 'Ramos Mejía',
            'partido': 'La Matanza',
            'provincia': 'Buenos Aires',
            'codigo_postal': 'B1704',
            'direccion_formateada': 'Av. Rivadavia 14500, B1704 Ramos Mejía, Provincia de Buenos Aires',
            'place_id': 'ChIJ-ejemplo',
            'latitud': Decimal('-34.641300'),
            'longitud': Decimal('-58.564000'),
        })
        address.refresh_from_db()
        assert address.place_id == 'ChIJ-ejemplo'
        assert address.latitud == Decimal('-34.641300')
        assert address.longitud == Decimal('-58.564000')

    def test_modify_address_actualiza_campos(self):
        address = make_address(piso_depto=None)
        self.repository.modify_address(address, {'piso_depto': 'Local 2', 'codigo_postal': 'B1706'})
        address.refresh_from_db()
        assert address.piso_depto == 'Local 2'
        assert address.codigo_postal == 'B1706'

    def test_delete_address_elimina_de_db(self):
        address = make_address()
        self.repository.delete_address(address)
        assert not Direccion.objects.filter(id=address.id).exists()
