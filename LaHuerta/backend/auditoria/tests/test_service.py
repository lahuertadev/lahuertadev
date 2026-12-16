import datetime
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from simple_history.models import DeletedObject

from auditoria.exceptions import AuditEntityNotFoundException, AuditRecordNotFoundException
from auditoria.service import AuditService
from cheque.models import Cheque
from core.tests.mocks import mock_user
from pago_compra.models import PagoCompra
from tipo_pago.models import TipoPago


TRACKED_FIELDS = ('importe_abonado', 'estado_pago', 'tipo_pago', 'fecha_anulacion')


def _date(day, hour=10):
    return datetime.datetime(2026, 12, day, hour, 0, tzinfo=datetime.timezone.utc)


def _user(first_name='', last_name='', username='user'):
    user = mock_user(username=username, first_name=first_name, last_name=last_name)
    user.get_full_name.return_value = f'{first_name} {last_name}'.strip()
    return user


def _record(history_id, history_type, day, user=None, reason=None, **values):
    '''
    Versión del historial de un pago, como la devuelve el repositorio. diff_against compara los campos
    como lo hace django-simple-history: devuelve los que cambiaron con el valor anterior y el nuevo.
    '''
    data = {'importe_abonado': Decimal('1000.00'), 'estado_pago': 'VIGENTE', 'tipo_pago': None, 'fecha_anulacion': None}
    data.update(values)
    record = SimpleNamespace(
        history_id=history_id,
        history_type=history_type,
        history_date=_date(day),
        history_user=user,
        history_change_reason=reason,
        **data,
    )

    def diff_against(previous, foreign_keys_are_objs=False):
        changes = [
            SimpleNamespace(field=field, old=getattr(previous, field), new=getattr(record, field))
            for field in TRACKED_FIELDS
            if getattr(previous, field) != getattr(record, field)
        ]
        return SimpleNamespace(changes=changes)

    record.diff_against = diff_against
    return record


class _RelatedRecord:
    '''Registro relacionado (FK) de una versión: el historial lo muestra con su texto.'''

    def __init__(self, text):
        self.text = text

    def __str__(self):
        return self.text

    def __eq__(self, other):
        return isinstance(other, _RelatedRecord) and other.text == self.text


def _check_record(history_id, history_type, day, state, user=None):
    '''Versión del historial de un cheque: solo importa su estado.'''
    return SimpleNamespace(
        history_id=history_id, history_type=history_type, history_date=_date(day), history_user=user,
        history_change_reason=None, estado=state,
        diff_against=lambda previous, foreign_keys_are_objs=False: SimpleNamespace(
            changes=[SimpleNamespace(field='estado', old=previous.estado, new=state)],
        ),
    )


@pytest.fixture
def repository():
    repository = Mock()
    repository.get_model.return_value = PagoCompra
    repository.record_exists.return_value = True
    return repository


@pytest.fixture
def service(repository):
    return AuditService(audit_repository=repository)


# ── Entidad y registro ─────────────────────────────────────────────────────────

def test_unknown_entity_raises(service, repository):
    with pytest.raises(AuditEntityNotFoundException):
        service.get_audit_trail('producto', 1)

    repository.get_history.assert_not_called()


def test_record_without_history_that_does_not_exist_raises(service, repository):
    repository.get_history.return_value = []
    repository.record_exists.return_value = False

    with pytest.raises(AuditRecordNotFoundException):
        service.get_audit_trail('purchase-payment', 999)


def test_resolves_the_entity_model_and_reads_its_history(service, repository):
    repository.get_history.return_value = []

    service.get_audit_trail('purchase-payment', 42)

    repository.get_model.assert_called_once_with('pago_compra.PagoCompra')
    repository.get_history.assert_called_once_with(PagoCompra, 42)


def test_record_loaded_before_the_audit_has_no_data(service, repository):
    '''Lo cargado antes de DEV-156 no tiene historial: todo queda en None ("Sin registro").'''
    repository.get_history.return_value = []

    trail = service.get_audit_trail('purchase-payment', 42)

    assert trail == {
        'created_by': None, 'created_at': None,
        'updated_by': None, 'updated_at': None,
        'cancelled_by': None, 'cancelled_at': None,
        'changes': [],
    }


# ── Alta, modificación y anulación ─────────────────────────────────────────────

def test_created_by_is_the_user_of_the_creation(service, repository):
    pablo = _user('Pablo', 'Antúnez')
    repository.get_history.return_value = [_record(1, '+', 1, user=pablo)]

    trail = service.get_audit_trail('purchase-payment', 42)

    assert (trail['created_by'], trail['created_at']) == ('Pablo Antúnez', _date(1))
    assert (trail['updated_by'], trail['updated_at']) == (None, None)


def test_user_without_full_name_shows_the_username(service, repository):
    repository.get_history.return_value = [_record(1, '+', 1, user=_user(username='marta'))]

    trail = service.get_audit_trail('purchase-payment', 42)

    assert trail['created_by'] == 'marta'


def test_action_without_user_has_no_user(service, repository):
    '''Lo que hace el sistema (migraciones, comandos) no tiene usuario.'''
    repository.get_history.return_value = [_record(1, '+', 1, user=None)]

    trail = service.get_audit_trail('purchase-payment', 42)

    assert trail['created_by'] is None
    assert trail['created_at'] == _date(1)


def test_updated_by_is_the_last_modification(service, repository):
    pablo, marta = _user('Pablo', 'Antúnez'), _user('Marta', 'Gómez')
    repository.get_history.return_value = [
        _record(1, '+', 1, user=pablo),
        _record(2, '~', 3, user=marta, importe_abonado=Decimal('1500.00')),
        _record(3, '~', 5, user=pablo, importe_abonado=Decimal('2000.00')),
    ]

    trail = service.get_audit_trail('purchase-payment', 42)

    assert (trail['updated_by'], trail['updated_at']) == ('Pablo Antúnez', _date(5))


def test_save_without_changes_is_not_a_modification(service, repository):
    pablo, marta = _user('Pablo', 'Antúnez'), _user('Marta', 'Gómez')
    repository.get_history.return_value = [
        _record(1, '+', 1, user=pablo),
        _record(2, '~', 3, user=marta, importe_abonado=Decimal('1500.00')),
        _record(3, '~', 5, user=pablo, importe_abonado=Decimal('1500.00')),
    ]

    trail = service.get_audit_trail('purchase-payment', 42)

    assert (trail['updated_by'], trail['updated_at']) == ('Marta Gómez', _date(3))
    assert [change['id'] for change in trail['changes']] == [2, 1]


def test_cancelled_by_is_the_user_that_cancelled_it(service, repository):
    pablo, marta = _user('Pablo', 'Antúnez'), _user('Marta', 'Gómez')
    repository.get_history.return_value = [
        _record(1, '+', 1, user=pablo),
        _record(2, '~', 10, user=marta, estado_pago='ANULADO', fecha_anulacion=datetime.date(2026, 12, 10)),
    ]

    trail = service.get_audit_trail('purchase-payment', 42)

    assert (trail['cancelled_by'], trail['cancelled_at']) == ('Marta Gómez', _date(10))


def test_not_cancelled_record_has_no_cancellation(service, repository):
    repository.get_history.return_value = [_record(1, '+', 1, user=_user('Pablo', 'Antúnez'))]

    trail = service.get_audit_trail('purchase-payment', 42)

    assert (trail['cancelled_by'], trail['cancelled_at']) == (None, None)


def test_cancellation_compares_the_text_of_a_foreign_key_state(service, repository):
    '''El estado del cheque es FK a EstadoCheque: se compara con su descripción (su __str__).'''
    marta = _user('Marta', 'Gómez')
    repository.get_model.return_value = Cheque
    repository.get_history.return_value = [
        _check_record(1, '+', 1, _RelatedRecord('EN_CARTERA')),
        _check_record(2, '~', 4, _RelatedRecord('ANULADO'), user=marta),
    ]

    trail = service.get_audit_trail('checks', 7)

    assert (trail['cancelled_by'], trail['cancelled_at']) == ('Marta Gómez', _date(4))


def test_record_that_leaves_the_cancelled_state_is_no_longer_cancelled(service, repository):
    repository.get_model.return_value = Cheque
    repository.get_history.return_value = [
        _check_record(1, '+', 1, _RelatedRecord('EN_CARTERA')),
        _check_record(2, '~', 4, _RelatedRecord('ANULADO')),
        _check_record(3, '~', 6, _RelatedRecord('EN_CARTERA')),
    ]

    trail = service.get_audit_trail('checks', 7)

    assert trail['cancelled_by'] is None
    assert trail['cancelled_at'] is None


def test_entity_without_cancellation_never_reports_one(service, repository):
    repository.get_history.return_value = [_record(1, '+', 1, user=_user('Pablo', 'Antúnez'), estado_pago='ANULADO')]

    trail = service.get_audit_trail('expense', 42)

    assert trail['cancelled_by'] is None


# ── Lista de cambios ───────────────────────────────────────────────────────────

def test_changes_are_listed_newest_first_with_their_type(service, repository):
    pablo = _user('Pablo', 'Antúnez')
    repository.get_history.return_value = [
        _record(1, '+', 1, user=pablo),
        _record(2, '~', 3, user=pablo, importe_abonado=Decimal('1500.00')),
        _record(3, '-', 5, user=pablo, importe_abonado=Decimal('1500.00')),
    ]

    trail = service.get_audit_trail('purchase-payment', 42)

    assert [(change['id'], change['type'], change['type_label']) for change in trail['changes']] == [
        (3, 'deleted', 'Baja'),
        (2, 'updated', 'Modificación'),
        (1, 'created', 'Alta'),
    ]


def test_modification_lists_each_field_with_its_old_and_new_value(service, repository):
    marta = _user('Marta', 'Gómez')
    repository.get_history.return_value = [
        _record(1, '+', 1),
        _record(2, '~', 3, user=marta, importe_abonado=Decimal('1500.00'), reason='Corrección de importe'),
    ]

    change = service.get_audit_trail('purchase-payment', 42)['changes'][0]

    assert change['user'] == 'Marta Gómez'
    assert change['date'] == _date(3)
    assert change['reason'] == 'Corrección de importe'
    assert change['fields'] == [
        {'field': 'importe_abonado', 'label': 'Importe abonado', 'old': '1000.00', 'new': '1500.00'},
    ]


def test_choices_show_their_label_and_dates_their_iso_format(service, repository):
    repository.get_history.return_value = [
        _record(1, '+', 1),
        _record(2, '~', 10, estado_pago='ANULADO', fecha_anulacion=datetime.date(2026, 12, 10)),
    ]

    fields = service.get_audit_trail('purchase-payment', 42)['changes'][0]['fields']

    assert {'field': 'estado_pago', 'label': 'Estado pago', 'old': 'Vigente', 'new': 'Anulado'} in fields
    assert {'field': 'fecha_anulacion', 'label': 'Fecha anulacion', 'old': None, 'new': '2026-12-10'} in fields


def test_foreign_keys_show_the_related_record(service, repository):
    cash = _RelatedRecord('Efectivo')
    repository.get_history.return_value = [
        _record(1, '+', 1, tipo_pago=cash),
        _record(2, '~', 3, tipo_pago=DeletedObject(TipoPago, 9)),
    ]

    fields = service.get_audit_trail('purchase-payment', 42)['changes'][0]['fields']

    assert fields == [
        {'field': 'tipo_pago', 'label': 'Tipo pago', 'old': 'Efectivo', 'new': 'Registro borrado (id 9)'},
    ]


def test_first_version_of_an_old_record_is_a_modification_without_detail(service, repository):
    '''Un registro anterior a DEV-156 no tiene alta: su primera versión no tiene con qué compararse.'''
    marta = _user('Marta', 'Gómez')
    repository.get_history.return_value = [_record(1, '~', 3, user=marta)]

    trail = service.get_audit_trail('purchase-payment', 42)

    assert trail['created_by'] is None
    assert trail['updated_by'] == 'Marta Gómez'
    assert trail['changes'][0]['fields'] == []
