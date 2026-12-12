import importlib

import pytest
from django.apps import apps

from tutorial.models import Tutorial, TutorialPaso

address_search = importlib.import_module('tutorial.migrations.0019_tutorial_clientes_direccion_google')

# Pasos del tutorial de clientes antes del cambio (los tests corren sin migraciones: se cargan acá).
OLD_STEPS = [
    ('list-add', 'route', None, False, False),
    ('client-cuit', 'check', 'filled', True, False),
    ('client-business-name', 'check', 'filled', True, False),
    ('client-province', 'check', 'filled', False, False),
    ('client-city', 'check', 'filled', False, False),
    ('client-district', 'check', 'filled', False, False),
    ('client-delivery-toggle', 'next', None, False, False),
    ('client-delivery-province', 'check', 'filled', False, True),
    ('client-delivery-city', 'check', 'filled', False, True),
    ('client-delivery-district', 'check', 'filled', False, True),
    ('client-delivery-address', 'check', 'filled', True, True),
    ('client-iva-condition', 'check', 'filled', False, False),
]


@pytest.fixture
def clients_tutorial(db):
    tutorial = Tutorial.objects.create(clave='clients', titulo='Clientes', descripcion='Alta de clientes', seccion='Clientes')
    TutorialPaso.objects.bulk_create([
        TutorialPaso(
            tutorial=tutorial, orden=index, ruta='/client/create', elemento=element, titulo=element, descripcion=element,
            avance=advance, condicion=check, confirmar=confirm, opcional=optional,
        )
        for index, (element, advance, check, confirm, optional) in enumerate(OLD_STEPS, start=1)
    ])
    address_search.use_address_search(apps, None)
    return tutorial


def client_steps():
    return list(TutorialPaso.objects.filter(tutorial__clave='clients').order_by('orden'))


def elements():
    return [step.elemento for step in client_steps()]


@pytest.mark.usefixtures('clients_tutorial')
class TestClientsAddressSteps:

    def test_la_direccion_es_un_paso_del_buscador_en_lugar_de_los_selects(self):
        names = elements()

        assert names == [
            'list-add', 'client-cuit', 'client-business-name', 'client-address', 'client-delivery-toggle',
            'client-delivery-address', 'client-iva-condition',
        ]
        assert not {'client-province', 'client-city', 'client-district', 'client-delivery-province'} & set(names)
        assert names.index('client-business-name') + 1 == names.index('client-address')
        address = next(step for step in client_steps() if step.elemento == 'client-address')
        assert (address.avance, address.condicion, address.opcional) == ('check', 'complete', False)

    def test_la_de_entrega_sigue_opcional_y_se_completa_al_elegir(self):
        delivery = next(step for step in client_steps() if step.elemento == 'client-delivery-address')

        assert (delivery.condicion, delivery.confirmar, delivery.opcional) == ('complete', False, True)

    def test_sin_el_tutorial_no_hace_nada(self, db):
        Tutorial.objects.all().delete()

        address_search.use_address_search(apps, None)
        address_search.use_district_selects(apps, None)

        assert not TutorialPaso.objects.exists()

    def test_el_orden_queda_correlativo(self):
        assert [step.orden for step in client_steps()] == list(range(1, len(client_steps()) + 1))

    def test_la_reversa_vuelve_a_los_selects_y_se_puede_aplicar_de_nuevo(self):
        after = elements()

        address_search.use_district_selects(apps, None)
        reverted = elements()
        assert reverted == [step[0] for step in OLD_STEPS]
        delivery = TutorialPaso.objects.get(elemento='client-delivery-address')
        assert (delivery.condicion, delivery.confirmar) == ('filled', True)

        address_search.use_address_search(apps, None)
        assert elements() == after
