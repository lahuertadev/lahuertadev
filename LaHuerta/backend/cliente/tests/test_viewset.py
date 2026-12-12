import pytest
from decimal import Decimal

from rest_framework.test import APIRequestFactory
from rest_framework.request import Request
from rest_framework.parsers import JSONParser

from cliente.models import Cliente, Direccion
from cliente.views import ClientViewSet
from cliente.interfaces import IClientRepository
from cliente.exceptions import ClientNotFoundException
from contacto.models import Contacto
from core.tests.factories import make_address, make_bill, make_client, make_client_payment, make_contact, make_price_list, make_vat_condition


# ── Fixtures DB ────────────────────────────────────────────────────────────────

@pytest.fixture
def factory():
    return APIRequestFactory()


@pytest.fixture
def db_setup(db):
    condicion_iva = make_vat_condition(descripcion='RI')
    cliente = make_client(
        cuit='20123456789',
        razon_social='Cliente Test S.A.',
        cuenta_corriente=Decimal('10000.00'),
        condicion_IVA=condicion_iva,
    )
    contacto = make_contact(cliente=cliente, numero='1122334455')
    return {
        'cliente': cliente,
        'contacto': contacto,
        'condicion_iva': condicion_iva,
    }


def _google_address(**overrides):
    '''
    Dirección como la manda el buscador de Google.
    '''
    address = {
        'calle': 'Avenida Rivadavia',
        'numero': '14500',
        'piso_depto': '',
        'localidad': 'Ramos Mejía',
        'partido': 'La Matanza',
        'provincia': 'Buenos Aires',
        'codigo_postal': 'B1704',
        'direccion_formateada': 'Av. Rivadavia 14500, B1704 Ramos Mejía, Provincia de Buenos Aires',
        'place_id': 'ChIJ-rivadavia-14500',
        'latitud': '-34.641300',
        'longitud': '-58.564000',
    }
    address.update(overrides)
    return address


def _manual_address(**overrides):
    '''
    Dirección escrita a mano (Google no respondió): sin place_id, coordenadas ni dirección formateada.
    '''
    address = {
        'calle': 'av. corrientes',
        'numero': '1234',
        'piso_depto': 'pb dto 4',
        'localidad': 'balvanera',
        'partido': '',
        'provincia': 'ciudad autónoma de buenos aires',
        'codigo_postal': '',
    }
    address.update(overrides)
    return address


# ── Fake repo ──────────────────────────────────────────────────────────────────

class FakeClientRepo(IClientRepository):
    def __init__(self):
        self._items = {}

    def _add(self, client):
        self._items[client.id] = client
        return client

    def get_all_clients(self, cuit=None, searchQuery=None, address=None, state=None):
        queryset = Cliente.objects.all()
        if state:
            queryset = queryset.filter(estado=state == 'ACTIVO')
        return queryset

    def get_client_by_id(self, id):
        return Cliente.objects.filter(id=id).first()

    def get_client_by_cuit(self, cuit):
        return Cliente.objects.filter(cuit=cuit).first()

    def create_client(self, data):
        client = Cliente(**data)
        client.save()
        return client

    def modify_client(self, client, data):
        for key, value in data.items():
            setattr(client, key, value)
        client.save()
        return client

    def delete_client(self, client):
        client.delete()

    def update_balance(self, client):
        client.save(update_fields=['cuenta_corriente'])
        return client


def _make_viewset():
    repo = FakeClientRepo()
    return ClientViewSet(repository=repo), repo


def _base_payload(db_setup, **overrides):
    payload = {
        'cuit': '20999888777',
        'razon_social': 'Nuevo Cliente SRL',
        'cuenta_corriente': '0.00',
        'contactos': [{'numero': '1133445566'}],
        'direccion': _google_address(),
        'condicion_IVA': db_setup['condicion_iva'].id,
        'fecha_inicio_ventas': '2024-01-01',
        'estado': True,
    }
    payload.update(overrides)
    return payload


# ── LIST ───────────────────────────────────────────────────────────────────────

@pytest.mark.django_db
def test_list_empty(factory):
    vs, _ = _make_viewset()
    response = vs.list(Request(factory.get('/client/'), parsers=[JSONParser()]))
    assert response.status_code == 200
    assert response.data == []


@pytest.mark.django_db
def test_list_returns_clients(factory, db_setup):
    vs, _ = _make_viewset()
    response = vs.list(Request(factory.get('/client/'), parsers=[JSONParser()]))
    assert response.status_code == 200
    assert len(response.data) == 1
    assert response.data[0]['razon_social'] == 'Cliente Test S.A.'


@pytest.mark.django_db
def test_list_filter_by_cuit(factory, db_setup):
    vs, _ = _make_viewset()
    request = factory.get('/client/', {'cuit': '20123456789'})
    response = vs.list(Request(request, parsers=[JSONParser()]))
    assert response.status_code == 200
    assert len(response.data) == 1


@pytest.mark.django_db
def test_list_filter_by_search_query(factory, db_setup):
    vs, _ = _make_viewset()
    request = factory.get('/client/', {'searchQuery': 'Test SA'})
    response = vs.list(Request(request, parsers=[JSONParser()]))
    assert response.status_code == 200
    assert len(response.data) == 1


@pytest.mark.django_db
def test_list_filter_by_state(factory, db_setup):
    vs, _ = _make_viewset()
    active = vs.list(Request(factory.get('/client/', {'state': 'ACTIVO'}), parsers=[JSONParser()]))
    inactive = vs.list(Request(factory.get('/client/', {'state': 'INACTIVO'}), parsers=[JSONParser()]))
    assert len(active.data) == 1
    assert inactive.data == []


@pytest.mark.django_db
def test_list_invalid_state_returns_400(factory, db_setup):
    vs, _ = _make_viewset()
    response = vs.list(Request(factory.get('/client/', {'state': 'OTRO'}), parsers=[JSONParser()]))
    assert response.status_code == 400


# ── RETRIEVE ───────────────────────────────────────────────────────────────────

@pytest.mark.django_db
def test_retrieve_success(factory, db_setup):
    vs, _ = _make_viewset()
    client = db_setup['cliente']
    response = vs.retrieve(
        Request(factory.get(f'/client/{client.id}/'), parsers=[JSONParser()]),
        pk=client.id,
    )
    assert response.status_code == 200
    assert response.data['id'] == client.id
    assert response.data['cuenta_corriente'] == '10000.00'


@pytest.mark.django_db
def test_retrieve_not_found(factory):
    vs, _ = _make_viewset()
    response = vs.retrieve(
        Request(factory.get('/client/9999/'), parsers=[JSONParser()]),
        pk=9999,
    )
    assert response.status_code == 404
    assert 'no encontrado' in response.data['detail'].lower()


# ── CREATE ─────────────────────────────────────────────────────────────────────

@pytest.mark.django_db
def test_create_success(factory, db_setup):
    vs, _ = _make_viewset()
    payload = _base_payload(db_setup)
    response = vs.create(Request(factory.post('/client/', payload, format='json'), parsers=[JSONParser()]))
    assert response.status_code == 201
    assert response.data['razon_social'] == 'Nuevo Cliente S.R.L.'


@pytest.mark.django_db
def test_create_con_saldo_inicial(factory, db_setup):
    vs, _ = _make_viewset()
    payload = _base_payload(db_setup, cuenta_corriente='500000.00')
    response = vs.create(Request(factory.post('/client/', payload, format='json'), parsers=[JSONParser()]))
    assert response.status_code == 201
    assert response.data['cuenta_corriente'] == '500000.00'


@pytest.mark.django_db
def test_create_con_saldo_inicial_negativo(factory, db_setup):
    vs, _ = _make_viewset()
    payload = _base_payload(db_setup, cuenta_corriente='-500000.00')
    response = vs.create(Request(factory.post('/client/', payload, format='json'), parsers=[JSONParser()]))
    assert response.status_code == 201
    assert response.data['cuenta_corriente'] == '-500000.00'


@pytest.mark.django_db
def test_create_cuit_duplicado(factory, db_setup):
    vs, _ = _make_viewset()
    payload = _base_payload(db_setup, cuit='20123456789')
    response = vs.create(Request(factory.post('/client/', payload, format='json'), parsers=[JSONParser()]))
    assert response.status_code == 400


@pytest.mark.django_db
def test_create_razon_social_duplicada(factory, db_setup):
    vs, _ = _make_viewset()
    # Escrita distinto a la existente ('Cliente Test S.A.'): se normaliza y choca igual.
    payload = _base_payload(db_setup, razon_social='cliente TEST sa')
    response = vs.create(Request(factory.post('/client/', payload, format='json'), parsers=[JSONParser()]))
    assert response.status_code == 400


@pytest.mark.django_db
def test_create_campos_obligatorios_faltantes(factory):
    vs, _ = _make_viewset()
    response = vs.create(Request(factory.post('/client/', {}, format='json'), parsers=[JSONParser()]))
    assert response.status_code == 400
    assert 'cuit' in response.data


@pytest.mark.django_db
def test_create_con_lista_de_precios(factory, db_setup):
    vs, _ = _make_viewset()
    price_list = make_price_list(descripcion='Lista General')
    payload = _base_payload(db_setup, lista_precios=price_list.id)
    response = vs.create(Request(factory.post('/client/', payload, format='json'), parsers=[JSONParser()]))
    assert response.status_code == 201
    assert response.data['lista_precios']['id'] == price_list.id


@pytest.mark.django_db
def test_create_sin_lista_de_precios(factory, db_setup):
    vs, _ = _make_viewset()
    payload = _base_payload(db_setup, lista_precios=None)
    response = vs.create(Request(factory.post('/client/', payload, format='json'), parsers=[JSONParser()]))
    assert response.status_code == 201
    assert response.data['lista_precios'] is None
    assert Cliente.objects.get(id=response.data['id']).lista_precios is None


@pytest.mark.django_db
def test_create_capitaliza_nombres(factory, db_setup):
    vs, _ = _make_viewset()
    payload = _base_payload(
        db_setup,
        razon_social='comedor iGLESIA San Justo sa',
        nombre_fantasia='el COMEDOR de  san justo',
    )
    response = vs.create(Request(factory.post('/client/', payload, format='json'), parsers=[JSONParser()]))
    assert response.status_code == 201
    assert response.data['razon_social'] == 'Comedor Iglesia San Justo S.A.'
    assert response.data['nombre_fantasia'] == 'El Comedor De San Justo'


@pytest.mark.django_db
def test_create_normaliza_la_direccion_escrita_a_mano(factory, db_setup):
    vs, _ = _make_viewset()
    payload = _base_payload(db_setup, razon_social='dr gomez srl', direccion=_manual_address())
    response = vs.create(Request(factory.post('/client/', payload, format='json'), parsers=[JSONParser()]))
    assert response.status_code == 201
    address = response.data['direccion']
    assert address['calle'] == 'Av. Corrientes'
    assert address['piso_depto'] == 'PB Dpto. 4'
    assert address['localidad'] == 'Balvanera'
    assert address['provincia'] == 'Ciudad Autónoma de Buenos Aires'
    assert address['partido'] is None
    assert address['codigo_postal'] is None
    assert address['place_id'] is None
    assert address['latitud'] is None
    assert address['direccion_formateada'] == 'Av. Corrientes 1234, Balvanera, Ciudad Autónoma de Buenos Aires'
    # La razón social no es una dirección: "Dr" queda como está.
    assert response.data['razon_social'] == 'Dr Gomez S.R.L.'


@pytest.mark.django_db
def test_create_guarda_la_direccion_de_google_como_llega(factory, db_setup):
    vs, _ = _make_viewset()
    payload = _base_payload(db_setup, direccion=_google_address(piso_depto='local 2'))
    response = vs.create(Request(factory.post('/client/', payload, format='json'), parsers=[JSONParser()]))
    assert response.status_code == 201
    address = Cliente.objects.get(id=response.data['id']).direccion
    assert address.calle == 'Avenida Rivadavia'
    assert address.numero == '14500'
    assert address.partido == 'La Matanza'
    assert address.direccion_formateada == 'Av. Rivadavia 14500, B1704 Ramos Mejía, Provincia de Buenos Aires'
    assert address.place_id == 'ChIJ-rivadavia-14500'
    assert address.latitud == Decimal('-34.641300')
    assert address.longitud == Decimal('-58.564000')
    # El piso/depto se escribe siempre a mano: se normaliza aunque la dirección sea de Google.
    assert address.piso_depto == 'Local 2'


@pytest.mark.django_db
def test_create_guarda_la_referencia_como_llega(factory, db_setup):
    vs, _ = _make_viewset()
    payload = _base_payload(db_setup, direccion=_google_address(referencia='  portón verde, tocar timbre 2 '))
    response = vs.create(Request(factory.post('/client/', payload, format='json'), parsers=[JSONParser()]))
    assert response.status_code == 201
    assert response.data['direccion']['referencia'] == 'portón verde, tocar timbre 2'


@pytest.mark.django_db
def test_create_referencia_vacia_queda_en_null(factory, db_setup):
    vs, _ = _make_viewset()
    payload = _base_payload(db_setup, direccion=_manual_address(referencia='   '))
    response = vs.create(Request(factory.post('/client/', payload, format='json'), parsers=[JSONParser()]))
    assert response.status_code == 201
    address = Cliente.objects.get(id=response.data['id']).direccion
    assert address.referencia is None


@pytest.mark.django_db
def test_create_piso_depto_largo_devuelve_400(factory, db_setup):
    vs, _ = _make_viewset()
    payload = _base_payload(db_setup, direccion=_google_address(piso_depto='esquina con el portón verde'))
    response = vs.create(Request(factory.post('/client/', payload, format='json'), parsers=[JSONParser()]))
    assert response.status_code == 400
    assert 'hasta 20 caracteres' in str(response.data['direccion']['piso_depto'][0])


@pytest.mark.django_db
def test_create_sin_direccion(factory, db_setup):
    vs, _ = _make_viewset()
    payload = _base_payload(db_setup)
    payload.pop('direccion')
    response = vs.create(Request(factory.post('/client/', payload, format='json'), parsers=[JSONParser()]))
    assert response.status_code == 400
    assert 'direccion' in response.data
    assert not Cliente.objects.filter(cuit=payload['cuit']).exists()


@pytest.mark.django_db
@pytest.mark.parametrize('field', ['calle', 'localidad', 'provincia'])
def test_create_direccion_sin_campo_obligatorio(factory, db_setup, field):
    vs, _ = _make_viewset()
    payload = _base_payload(db_setup, direccion=_manual_address(**{field: '  '}))
    response = vs.create(Request(factory.post('/client/', payload, format='json'), parsers=[JSONParser()]))
    assert response.status_code == 400
    assert field in response.data['direccion']
    assert Direccion.objects.count() == 1  # solo la del cliente de db_setup


@pytest.mark.django_db
def test_create_direccion_con_latitud_sin_longitud(factory, db_setup):
    vs, _ = _make_viewset()
    payload = _base_payload(db_setup, direccion=_google_address(longitud=None))
    response = vs.create(Request(factory.post('/client/', payload, format='json'), parsers=[JSONParser()]))
    assert response.status_code == 400
    assert 'direccion' in response.data


@pytest.mark.django_db
def test_create_direccion_con_coordenadas_fuera_de_rango(factory, db_setup):
    vs, _ = _make_viewset()
    payload = _base_payload(db_setup, direccion=_google_address(latitud='-134.000000'))
    response = vs.create(Request(factory.post('/client/', payload, format='json'), parsers=[JSONParser()]))
    assert response.status_code == 400
    assert 'latitud' in response.data['direccion']


@pytest.mark.django_db
def test_create_que_falla_no_deja_direcciones_sueltas(factory, db_setup):
    vs, _ = _make_viewset()
    payload = _base_payload(db_setup, contactos=[{'id': 9999, 'numero': '1133445566'}])
    response = vs.create(Request(factory.post('/client/', payload, format='json'), parsers=[JSONParser()]))
    assert response.status_code == 400
    assert Direccion.objects.count() == 1  # solo la del cliente de db_setup


# ── UPDATE ─────────────────────────────────────────────────────────────────────

@pytest.mark.django_db
def test_update_success(factory, db_setup):
    vs, _ = _make_viewset()
    client = db_setup['cliente']
    payload = _base_payload(db_setup, cuit=client.cuit, razon_social='Nombre Actualizado')
    response = vs.update(
        Request(factory.put(f'/client/{client.id}/', payload, format='json'), parsers=[JSONParser()]),
        pk=client.id,
    )
    assert response.status_code == 200
    assert response.data['razon_social'] == 'Nombre Actualizado'


@pytest.mark.django_db
def test_update_cuenta_corriente(factory, db_setup):
    vs, _ = _make_viewset()
    client = db_setup['cliente']
    payload = _base_payload(db_setup, cuit=client.cuit, razon_social=client.razon_social, cuenta_corriente='99999.99')
    response = vs.update(
        Request(factory.put(f'/client/{client.id}/', payload, format='json'), parsers=[JSONParser()]),
        pk=client.id,
    )
    assert response.status_code == 200
    assert response.data['cuenta_corriente'] == '99999.99'


@pytest.mark.django_db
def test_update_not_found(factory, db_setup):
    vs, _ = _make_viewset()
    payload = _base_payload(db_setup)
    response = vs.update(
        Request(factory.put('/client/9999/', payload, format='json'), parsers=[JSONParser()]),
        pk=9999,
    )
    assert response.status_code == 404


@pytest.mark.django_db
def test_update_quita_lista_de_precios(factory, db_setup):
    vs, _ = _make_viewset()
    client = db_setup['cliente']
    client.lista_precios = make_price_list(descripcion='Lista General')
    client.save()
    payload = _base_payload(db_setup, cuit=client.cuit, razon_social=client.razon_social, lista_precios=None)
    response = vs.update(
        Request(factory.put(f'/client/{client.id}/', payload, format='json'), parsers=[JSONParser()]),
        pk=client.id,
    )
    assert response.status_code == 200
    assert response.data['lista_precios'] is None
    client.refresh_from_db()
    assert client.lista_precios is None


@pytest.mark.django_db
def test_update_asigna_lista_de_precios(factory, db_setup):
    vs, _ = _make_viewset()
    client = db_setup['cliente']
    price_list = make_price_list(descripcion='Lista General')
    payload = _base_payload(db_setup, cuit=client.cuit, razon_social=client.razon_social, lista_precios=price_list.id)
    response = vs.update(
        Request(factory.put(f'/client/{client.id}/', payload, format='json'), parsers=[JSONParser()]),
        pk=client.id,
    )
    assert response.status_code == 200
    assert response.data['lista_precios']['id'] == price_list.id


@pytest.mark.django_db
def test_update_capitaliza_razon_social(factory, db_setup):
    vs, _ = _make_viewset()
    client = db_setup['cliente']
    payload = _base_payload(db_setup, cuit=client.cuit, razon_social='verdulería LOS hermanos srl')
    response = vs.update(
        Request(factory.put(f'/client/{client.id}/', payload, format='json'), parsers=[JSONParser()]),
        pk=client.id,
    )
    assert response.status_code == 200
    assert response.data['razon_social'] == 'Verdulería Los Hermanos S.R.L.'


# ── DIRECCIÓN DE ENTREGA ───────────────────────────────────────────────────────

def _set_delivery_address(client, **overrides):
    client.direccion_entrega = make_address(**{'calle': 'Av. Corrientes', 'numero': '1234', **overrides})
    client.save()
    return client.direccion_entrega


@pytest.mark.django_db
def test_create_sin_direccion_de_entrega(factory, db_setup):
    vs, _ = _make_viewset()
    payload = _base_payload(db_setup)
    response = vs.create(Request(factory.post('/client/', payload, format='json'), parsers=[JSONParser()]))
    assert response.status_code == 201
    assert response.data['direccion_entrega'] is None


@pytest.mark.django_db
def test_create_con_direccion_de_entrega(factory, db_setup):
    vs, _ = _make_viewset()
    delivery = _google_address(calle='Avenida Corrientes', numero='1234', place_id='ChIJ-corrientes')
    payload = _base_payload(db_setup, direccion_entrega=delivery)
    response = vs.create(Request(factory.post('/client/', payload, format='json'), parsers=[JSONParser()]))
    assert response.status_code == 201
    assert response.data['direccion_entrega']['calle'] == 'Avenida Corrientes'
    client = Cliente.objects.get(id=response.data['id'])
    assert client.direccion_entrega.place_id == 'ChIJ-corrientes'
    assert client.direccion_entrega != client.direccion


@pytest.mark.django_db
def test_create_direccion_de_entrega_incompleta(factory, db_setup):
    vs, _ = _make_viewset()
    payload = _base_payload(db_setup, direccion_entrega=_manual_address(localidad=''))
    response = vs.create(Request(factory.post('/client/', payload, format='json'), parsers=[JSONParser()]))
    assert response.status_code == 400
    assert 'localidad' in response.data['direccion_entrega']


@pytest.mark.django_db
def test_retrieve_con_direcciones(factory, db_setup):
    vs, _ = _make_viewset()
    client = db_setup['cliente']
    _set_delivery_address(client, piso_depto='Local 2')
    response = vs.retrieve(
        Request(factory.get(f'/client/{client.id}/'), parsers=[JSONParser()]),
        pk=client.id,
    )
    assert response.status_code == 200
    assert response.data['direccion']['id'] == client.direccion.id
    assert response.data['direccion']['localidad'] == 'Ramos Mejía'
    assert response.data['direccion_entrega']['calle'] == 'Av. Corrientes'
    assert response.data['direccion_entrega']['piso_depto'] == 'Local 2'


@pytest.mark.django_db
def test_update_modifica_la_direccion_sin_crear_otra(factory, db_setup):
    vs, _ = _make_viewset()
    client = db_setup['cliente']
    address_id = client.direccion.id
    payload = _base_payload(
        db_setup, cuit=client.cuit, razon_social=client.razon_social,
        direccion=_google_address(calle='Avenida Gaona', numero='3500', localidad='Ciudadela'),
    )
    response = vs.update(
        Request(factory.put(f'/client/{client.id}/', payload, format='json'), parsers=[JSONParser()]),
        pk=client.id,
    )
    assert response.status_code == 200
    client.refresh_from_db()
    assert client.direccion.id == address_id
    assert client.direccion.calle == 'Avenida Gaona'
    assert client.direccion.localidad == 'Ciudadela'
    assert Direccion.objects.count() == 1


@pytest.mark.django_db
def test_update_completa_la_ubicacion_de_una_direccion_migrada(factory, db_setup):
    vs, _ = _make_viewset()
    client = db_setup['cliente']
    client.direccion.place_id = None
    client.direccion.latitud = None
    client.direccion.longitud = None
    client.direccion.save()
    payload = _base_payload(db_setup, cuit=client.cuit, razon_social=client.razon_social)
    response = vs.update(
        Request(factory.put(f'/client/{client.id}/', payload, format='json'), parsers=[JSONParser()]),
        pk=client.id,
    )
    assert response.status_code == 200
    client.direccion.refresh_from_db()
    assert client.direccion.place_id == 'ChIJ-rivadavia-14500'
    assert client.direccion.latitud == Decimal('-34.641300')


@pytest.mark.django_db
def test_update_agrega_direccion_de_entrega(factory, db_setup):
    vs, _ = _make_viewset()
    client = db_setup['cliente']
    payload = _base_payload(
        db_setup, cuit=client.cuit, razon_social=client.razon_social,
        direccion_entrega=_google_address(calle='Avenida Corrientes', numero='1234'),
    )
    response = vs.update(
        Request(factory.put(f'/client/{client.id}/', payload, format='json'), parsers=[JSONParser()]),
        pk=client.id,
    )
    assert response.status_code == 200
    client.refresh_from_db()
    assert client.direccion_entrega.calle == 'Avenida Corrientes'


@pytest.mark.django_db
def test_update_quita_direccion_de_entrega_y_la_elimina(factory, db_setup):
    vs, _ = _make_viewset()
    client = db_setup['cliente']
    delivery_address = _set_delivery_address(client)
    payload = _base_payload(db_setup, cuit=client.cuit, razon_social=client.razon_social, direccion_entrega=None)
    response = vs.update(
        Request(factory.put(f'/client/{client.id}/', payload, format='json'), parsers=[JSONParser()]),
        pk=client.id,
    )
    assert response.status_code == 200
    assert response.data['direccion_entrega'] is None
    client.refresh_from_db()
    assert client.direccion_entrega is None
    assert not Direccion.objects.filter(id=delivery_address.id).exists()


@pytest.mark.django_db
def test_update_direccion_invalida_no_guarda_nada(factory, db_setup):
    vs, _ = _make_viewset()
    client = db_setup['cliente']
    calle = client.direccion.calle
    payload = _base_payload(
        db_setup, cuit=client.cuit, razon_social='Nombre Que No Se Guarda', direccion=_manual_address(calle=''),
    )
    response = vs.update(
        Request(factory.put(f'/client/{client.id}/', payload, format='json'), parsers=[JSONParser()]),
        pk=client.id,
    )
    assert response.status_code == 400
    assert 'calle' in response.data['direccion']
    client.refresh_from_db()
    assert client.razon_social == 'Cliente Test S.A.'
    assert client.direccion.calle == calle


@pytest.mark.django_db
def test_partial_update_cambia_solo_el_piso_de_la_entrega(factory, db_setup):
    vs, _ = _make_viewset()
    client = db_setup['cliente']
    delivery_address = _set_delivery_address(client)
    payload = {'direccion_entrega': {'piso_depto': 'piso 3'}}
    response = vs.partial_update(
        Request(factory.patch(f'/client/{client.id}/', payload, format='json'), parsers=[JSONParser()]),
        pk=client.id,
    )
    assert response.status_code == 200
    delivery_address.refresh_from_db()
    assert delivery_address.piso_depto == 'Piso 3'
    assert delivery_address.calle == 'Av. Corrientes'
    assert delivery_address.direccion_formateada.startswith('Calle')  # la de la factory, sin cambios


@pytest.mark.django_db
def test_partial_update_sin_direcciones_no_las_toca(factory, db_setup):
    vs, _ = _make_viewset()
    client = db_setup['cliente']
    delivery_address = _set_delivery_address(client)
    response = vs.partial_update(
        Request(factory.patch(f'/client/{client.id}/', {'nombre_fantasia': 'Otro Nombre'}, format='json'), parsers=[JSONParser()]),
        pk=client.id,
    )
    assert response.status_code == 200
    client.refresh_from_db()
    assert client.direccion_entrega == delivery_address


# ── PARTIAL UPDATE ─────────────────────────────────────────────────────────────

@pytest.mark.django_db
def test_partial_update_solo_contactos(factory, db_setup):
    vs, _ = _make_viewset()
    client = db_setup['cliente']
    contact = db_setup['contacto']
    payload = {'contactos': [{'id': contact.id, 'numero': '9988776655', 'descripcion': 'Pagos'}]}
    response = vs.partial_update(
        Request(factory.patch(f'/client/{client.id}/', payload, format='json'), parsers=[JSONParser()]),
        pk=client.id,
    )
    assert response.status_code == 200
    assert response.data['contactos'] == [
        {'id': contact.id, 'numero': '9988776655', 'descripcion': 'Pagos', 'email': None},
    ]


@pytest.mark.django_db
def test_partial_update_sin_contactos_no_los_toca(factory, db_setup):
    vs, _ = _make_viewset()
    client = db_setup['cliente']
    response = vs.partial_update(
        Request(factory.patch(f'/client/{client.id}/', {'nombre_fantasia': 'Otro Nombre'}, format='json'), parsers=[JSONParser()]),
        pk=client.id,
    )
    assert response.status_code == 200
    assert [contact['numero'] for contact in response.data['contactos']] == ['1122334455']


@pytest.mark.django_db
def test_partial_update_contactos_vacios(factory, db_setup):
    vs, _ = _make_viewset()
    client = db_setup['cliente']
    response = vs.partial_update(
        Request(factory.patch(f'/client/{client.id}/', {'contactos': []}, format='json'), parsers=[JSONParser()]),
        pk=client.id,
    )
    assert response.status_code == 400
    assert 'contactos' in response.data
    assert Contacto.objects.filter(cliente=client).count() == 1


@pytest.mark.django_db
def test_partial_update_cuenta_corriente(factory, db_setup):
    vs, _ = _make_viewset()
    client = db_setup['cliente']
    response = vs.partial_update(
        Request(factory.patch(f'/client/{client.id}/', {'cuenta_corriente': '250000.00'}, format='json'), parsers=[JSONParser()]),
        pk=client.id,
    )
    assert response.status_code == 200
    assert response.data['cuenta_corriente'] == '250000.00'


@pytest.mark.django_db
def test_partial_update_not_found(factory):
    vs, _ = _make_viewset()
    response = vs.partial_update(
        Request(factory.patch('/client/9999/', {'nombre_fantasia': 'X'}, format='json'), parsers=[JSONParser()]),
        pk=9999,
    )
    assert response.status_code == 404


# ── CONTACTOS ──────────────────────────────────────────────────────────────────

@pytest.mark.django_db
def test_retrieve_incluye_contactos(factory, db_setup):
    vs, _ = _make_viewset()
    client = db_setup['cliente']
    response = vs.retrieve(Request(factory.get(f'/client/{client.id}/'), parsers=[JSONParser()]), pk=client.id)
    assert response.status_code == 200
    assert response.data['contactos'] == [
        {'id': db_setup['contacto'].id, 'numero': '1122334455', 'descripcion': None, 'email': None},
    ]


@pytest.mark.django_db
def test_create_con_varios_contactos(factory, db_setup):
    vs, _ = _make_viewset()
    payload = _base_payload(db_setup, contactos=[
        {'numero': '1155551234', 'descripcion': '', 'email': ''},
        {'numero': '1166667777', 'descripcion': 'Pagos', 'email': 'pagos@cliente.com'},
    ])
    response = vs.create(Request(factory.post('/client/', payload, format='json'), parsers=[JSONParser()]))
    assert response.status_code == 201
    contacts = [(c['numero'], c['descripcion'], c['email']) for c in response.data['contactos']]
    assert contacts == [('1155551234', None, None), ('1166667777', 'Pagos', 'pagos@cliente.com')]


@pytest.mark.django_db
def test_create_capitaliza_la_descripcion_del_contacto(factory, db_setup):
    vs, _ = _make_viewset()
    payload = _base_payload(db_setup, contactos=[{'numero': '1155551234', 'descripcion': '  marta COMPRAS '}])
    response = vs.create(Request(factory.post('/client/', payload, format='json'), parsers=[JSONParser()]))
    assert response.status_code == 201
    assert response.data['contactos'][0]['descripcion'] == 'Marta Compras'


@pytest.mark.django_db
@pytest.mark.parametrize('contacts', [[], None])
def test_create_sin_contactos(factory, db_setup, contacts):
    vs, _ = _make_viewset()
    payload = _base_payload(db_setup)
    if contacts is None:
        payload.pop('contactos')
    else:
        payload['contactos'] = contacts
    response = vs.create(Request(factory.post('/client/', payload, format='json'), parsers=[JSONParser()]))
    assert response.status_code == 400
    assert 'contactos' in response.data
    assert not Cliente.objects.filter(cuit=payload['cuit']).exists()


@pytest.mark.django_db
@pytest.mark.parametrize('contact', [
    {'numero': ''},
    {'numero': '1155551234', 'email': 'no-es-un-email'},
    {'numero': '1155551234', 'descripcion': 'x' * 51},
])
def test_create_contacto_invalido(factory, db_setup, contact):
    vs, _ = _make_viewset()
    payload = _base_payload(db_setup, contactos=[contact])
    response = vs.create(Request(factory.post('/client/', payload, format='json'), parsers=[JSONParser()]))
    assert response.status_code == 400
    assert 'contactos' in response.data


@pytest.mark.django_db
def test_update_modifica_agrega_y_elimina_contactos(factory, db_setup):
    vs, _ = _make_viewset()
    client = db_setup['cliente']
    kept = db_setup['contacto']
    removed = make_contact(cliente=client, numero='1100000000')
    payload = _base_payload(db_setup, cuit=client.cuit, razon_social=client.razon_social, contactos=[
        {'id': kept.id, 'numero': '1122334455', 'descripcion': 'Compras'},
        {'numero': '1177778888', 'email': 'nuevo@cliente.com'},
    ])
    response = vs.update(
        Request(factory.put(f'/client/{client.id}/', payload, format='json'), parsers=[JSONParser()]),
        pk=client.id,
    )
    assert response.status_code == 200
    contacts = list(Contacto.objects.filter(cliente=client).order_by('id'))
    assert [c.id for c in contacts][0] == kept.id
    assert [(c.numero, c.descripcion, c.email) for c in contacts] == [
        ('1122334455', 'Compras', None),
        ('1177778888', None, 'nuevo@cliente.com'),
    ]
    assert not Contacto.objects.filter(id=removed.id).exists()


@pytest.mark.django_db
def test_update_con_contacto_de_otro_cliente(factory, db_setup):
    vs, _ = _make_viewset()
    client = db_setup['cliente']
    other_client = make_client()
    other_contact = make_contact(cliente=other_client, numero='1144445555')
    payload = _base_payload(db_setup, cuit=client.cuit, razon_social='Nombre Que No Se Guarda', contactos=[
        {'id': other_contact.id, 'numero': '1199999999'},
    ])
    response = vs.update(
        Request(factory.put(f'/client/{client.id}/', payload, format='json'), parsers=[JSONParser()]),
        pk=client.id,
    )
    assert response.status_code == 400
    other_contact.refresh_from_db()
    assert other_contact.numero == '1144445555'
    client.refresh_from_db()
    assert client.razon_social == 'Cliente Test S.A.'
    assert Contacto.objects.filter(cliente=client).count() == 1


# ── DESTROY ────────────────────────────────────────────────────────────────────

@pytest.mark.django_db
def test_destroy_success(factory, db_setup):
    vs, _ = _make_viewset()
    client = db_setup['cliente']
    client_id = client.id
    response = vs.destroy(
        Request(factory.delete(f'/client/{client_id}/'), parsers=[JSONParser()]),
        pk=client_id,
    )
    assert response.status_code == 204
    assert Cliente.objects.filter(id=client_id).count() == 0


@pytest.mark.django_db
def test_destroy_not_found(factory):
    vs, _ = _make_viewset()
    response = vs.destroy(
        Request(factory.delete('/client/9999/'), parsers=[JSONParser()]),
        pk=9999,
    )
    assert response.status_code == 404


@pytest.mark.django_db
def test_destroy_bloqueado_con_factura(factory, db_setup):
    vs, _ = _make_viewset()
    client = db_setup['cliente']
    make_bill(cliente=client)
    response = vs.destroy(
        Request(factory.delete(f'/client/{client.id}/'), parsers=[JSONParser()]),
        pk=client.id,
    )
    assert response.status_code == 400
    assert 'facturas o pagos' in response.data['detail']
    assert Cliente.objects.filter(id=client.id).exists()


@pytest.mark.django_db
def test_destroy_bloqueado_con_pago(factory, db_setup):
    vs, _ = _make_viewset()
    client = db_setup['cliente']
    make_client_payment(cliente=client)
    response = vs.destroy(
        Request(factory.delete(f'/client/{client.id}/'), parsers=[JSONParser()]),
        pk=client.id,
    )
    assert response.status_code == 400
    assert 'facturas o pagos' in response.data['detail']
    assert Cliente.objects.filter(id=client.id).exists()
