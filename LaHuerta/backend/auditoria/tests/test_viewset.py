import datetime
import pytest
from decimal import Decimal
from unittest.mock import Mock

from django.test import Client
from rest_framework.parsers import JSONParser
from rest_framework.request import Request
from rest_framework.test import APIRequestFactory

from auditoria.views import AuditViewSet
from compra.constants import BuyState
from core.tests.factories import make_expense, make_expense_type, make_purchase, make_user
from gasto.models import Gasto
from autenticacion.models import Usuario


@pytest.fixture
def factory():
    return APIRequestFactory()


def _retrieve(factory, entity, pk, viewset=None):
    viewset = viewset or AuditViewSet()
    request = Request(factory.get(f'/audit/{entity}/{pk}/'), parsers=[JSONParser()])
    return viewset.retrieve(request, entity=entity, pk=pk)


# ── RETRIEVE ───────────────────────────────────────────────────────────────────

@pytest.mark.django_db
def test_retrieve_returns_who_created_updated_and_cancelled_the_record(factory):
    pablo = make_user(first_name='Pablo', last_name='Antúnez')
    marta = make_user(first_name='Marta', last_name='Gómez')
    buy = make_purchase(importe=Decimal('1000.00'))
    buy.history.update(history_user=pablo)
    buy.importe = Decimal('1200.00')
    buy._history_user = marta
    buy.save()
    buy.estado_compra = BuyState.ANULADA
    buy.fecha_anulacion = datetime.date(2026, 12, 10)
    buy._history_user = pablo
    buy.save()

    response = _retrieve(factory, 'buy', buy.id)

    assert response.status_code == 200
    assert response.data['created_by'] == 'Pablo Antúnez'
    assert response.data['updated_by'] == 'Pablo Antúnez'
    assert response.data['cancelled_by'] == 'Pablo Antúnez'
    assert [change['user'] for change in response.data['changes']] == ['Pablo Antúnez', 'Marta Gómez', 'Pablo Antúnez']
    assert response.data['changes'][1]['fields'] == [
        {'field': 'importe', 'label': 'Importe', 'old': '$1.000,00', 'new': '$1.200,00'},
    ]


@pytest.mark.django_db
def test_retrieve_of_a_record_loaded_before_the_audit_has_no_data(factory):
    expense = make_expense()
    expense.history.all().delete()

    response = _retrieve(factory, 'expense', expense.id)

    assert response.status_code == 200
    assert response.data == {
        'entity_label': 'Gastos', 'record_label': None,
        'created_by': None, 'created_at': None,
        'updated_by': None, 'updated_at': None,
        'cancelled_by': None, 'cancelled_at': None,
        'changes': [],
    }


@pytest.mark.django_db
def test_retrieve_unknown_entity_returns_404(factory):
    response = _retrieve(factory, 'producto', 1)

    assert response.status_code == 404
    assert response.data['detail'] == 'La entidad no tiene auditoría.'


@pytest.mark.django_db
def test_retrieve_unknown_record_returns_404(factory):
    response = _retrieve(factory, 'expense', 99999)

    assert response.status_code == 404
    assert response.data['detail'] == 'Registro no encontrado.'


def test_retrieve_unexpected_error_returns_500(factory):
    service = Mock()
    service.get_audit_trail.side_effect = Exception('boom')

    response = _retrieve(factory, 'expense', 1, viewset=AuditViewSet(service=service))

    assert response.status_code == 500
    assert response.data['detail'] == 'Error al obtener la auditoría.'


# ── Usuario del request (middleware) ───────────────────────────────────────────

@pytest.mark.django_db
def test_a_request_records_the_logged_in_user():
    '''
    El usuario sale de la sesión: el middleware de django-simple-history lo toma del request de
    Django, que ya autenticó AuthenticationMiddleware (DEV-156).
    '''
    user = make_user(first_name='Marta', last_name='Gómez')
    expense = make_expense(importe=Decimal('1000.00'))
    client = Client()
    client.force_login(user)

    response = client.put(
        f'/api/expense/{expense.id}/',
        data={'fecha': '2026-12-01', 'importe': '1500.00', 'tipo_gasto': make_expense_type().id},
        content_type='application/json',
    )

    assert response.status_code == 200
    last_version = Gasto.history.filter(id=expense.id).latest('history_date', 'history_id')
    assert (last_version.history_type, last_version.history_user_id) == ('~', user.id)

    partner = Client()
    partner.force_login(make_user(role=Usuario.SUPERUSER))
    audit = partner.get(f'/api/audit/expense/{expense.id}/').json()
    assert audit['updated_by'] == 'Marta Gómez'


@pytest.mark.django_db
def test_audit_requires_a_logged_in_user():
    expense = make_expense()

    response = Client().get(f'/api/audit/expense/{expense.id}/')

    assert response.status_code == 403


@pytest.mark.django_db
@pytest.mark.parametrize('role', [Usuario.ADMINISTRATOR, Usuario.EMPLOYEE])
def test_audit_is_forbidden_for_users_that_are_not_the_partner(role):
    expense = make_expense()
    client = Client()
    client.force_login(make_user(role=role))

    response = client.get(f'/api/audit/expense/{expense.id}/')

    assert response.status_code == 403


@pytest.mark.django_db
def test_audit_is_available_for_the_partner():
    expense = make_expense()
    client = Client()
    client.force_login(make_user(role=Usuario.SUPERUSER))

    response = client.get(f'/api/audit/expense/{expense.id}/')

    assert response.status_code == 200
    assert set(response.json()) == {
        'entity_label', 'record_label', 'created_by', 'created_at', 'updated_by', 'updated_at', 'cancelled_by', 'cancelled_at', 'changes',
    }



# ── LIST ───────────────────────────────────────────────────────────────────────

def _list(factory, query='', viewset=None):
    viewset = viewset or AuditViewSet(service=Mock(list_changes=Mock(return_value=[])))
    request = Request(factory.get(f'/audit/{query}'), parsers=[JSONParser()])
    return viewset.list(request)


def test_list_passes_the_filters_to_the_service(factory):
    service = Mock(list_changes=Mock(return_value=[]))

    response = _list(
        factory,
        '?fecha_desde=2026-12-01&fecha_hasta=2026-12-17&usuario=3&seccion=checks&tipo=cancelled',
        AuditViewSet(service=service),
    )

    assert response.status_code == 200
    service.list_changes.assert_called_once_with(
        date_from=datetime.date(2026, 12, 1),
        date_to=datetime.date(2026, 12, 17),
        user=3,
        entity='checks',
        change_type='cancelled',
    )


def test_list_without_filters_passes_none(factory):
    service = Mock(list_changes=Mock(return_value=[]))

    _list(factory, viewset=AuditViewSet(service=service))

    service.list_changes.assert_called_once_with(date_from=None, date_to=None, user=None, entity=None, change_type=None)


@pytest.mark.parametrize('query', [
    '?seccion=nope',
    '?tipo=nope',
    '?usuario=abc',
    '?fecha_desde=2026-12-10&fecha_hasta=2026-12-01',
])
def test_list_with_invalid_filters_returns_400(factory, query):
    from rest_framework.exceptions import ValidationError

    with pytest.raises(ValidationError):
        _list(factory, query)


def test_list_unexpected_error_returns_500(factory):
    service = Mock(list_changes=Mock(side_effect=Exception('boom')))

    response = _list(factory, viewset=AuditViewSet(service=service))

    assert response.status_code == 500
    assert response.data['detail'] == 'Error al obtener la auditoría.'


@pytest.mark.django_db
def test_list_returns_the_changes_of_every_section_for_the_partner():
    marta = make_user(first_name='Marta', last_name='Gómez')
    buy = make_purchase(fecha=datetime.date(2026, 12, 5))
    buy.history.update(history_user=marta)
    make_expense()
    client = Client()
    client.force_login(make_user(role=Usuario.SUPERUSER))

    response = client.get('/api/audit/')

    assert response.status_code == 200
    rows = {(row['entity'], row['type']): row for row in response.json()}
    # make_purchase también da de alta a su proveedor.
    assert set(rows) == {('buy', 'created'), ('expense', 'created'), ('supplier', 'created')}
    assert rows[('buy', 'created')]['user'] == 'Marta Gómez'
    assert rows[('buy', 'created')]['record_label'] == f'Compra N.º {buy.id} del 05/12/2026'


@pytest.mark.django_db
def test_list_with_invalid_filter_returns_400_over_http():
    client = Client()
    client.force_login(make_user(role=Usuario.SUPERUSER))

    response = client.get('/api/audit/?fecha_desde=2026-12-10&fecha_hasta=2026-12-01')

    assert response.status_code == 400
    assert 'fecha_hasta' in response.json()


@pytest.mark.django_db
@pytest.mark.parametrize('role', [Usuario.ADMINISTRATOR, Usuario.EMPLOYEE])
def test_list_is_forbidden_for_users_that_are_not_the_partner(role):
    client = Client()
    client.force_login(make_user(role=role))

    assert client.get('/api/audit/').status_code == 403
