import datetime
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from simple_history.models import DeletedObject

from auditoria.exceptions import AuditEntityNotFoundException, AuditRecordNotFoundException
from auditoria.constants import AUDIT_LIST_LIMIT, AUDITED_ENTITIES
from auditoria.service import AuditService
from cheque.models import Cheque
from compra.models import Compra
from gasto.models import Gasto
from core.tests.mocks import mock_bill_type, mock_user
from factura.models import Factura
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
        'entity_label': 'Pagos de compras', 'record_label': None,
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
        {'field': 'importe_abonado', 'label': 'Importe abonado', 'old': '$1.000,00', 'new': '$1.500,00'},
    ]


def test_amounts_show_thousands_separator_and_negative_sign(service, repository):
    repository.get_history.return_value = [
        _record(1, '+', 1, importe_abonado=Decimal('0.00')),
        _record(2, '~', 2, importe_abonado=Decimal('2100000.00')),
        _record(3, '~', 3, importe_abonado=Decimal('-1500.50')),
    ]

    changes = service.get_audit_trail('purchase-payment', 42)['changes']
    values = [(c['fields'][0]['old'], c['fields'][0]['new']) for c in changes if c['fields']]

    assert ('$0,00', '$2.100.000,00') in values
    assert ('$2.100.000,00', '-$1.500,50') in values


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



# ── Listado general ────────────────────────────────────────────────────────────

def _list_record(history_id, day, history_type='~', user=None, cancelled=None, **values):
    '''Versión del historial como la devuelve get_changes; audit_cancelled solo si la entidad se anula.'''
    data = dict(history_id=history_id, history_type=history_type, history_date=_date(day), history_user=user, id=7)
    if cancelled is not None:
        data['audit_cancelled'] = cancelled
    data.update(values)
    return SimpleNamespace(**data)


@pytest.fixture
def list_repository():
    repository = Mock()
    repository.get_model.side_effect = lambda label: {'compra.Compra': Compra, 'gasto.Gasto': Gasto}.get(label, Gasto)
    repository.get_changes.return_value = []
    return repository


@pytest.fixture
def list_service(list_repository):
    return AuditService(audit_repository=list_repository)


def test_list_unknown_entity_raises(list_service):
    with pytest.raises(AuditEntityNotFoundException):
        list_service.list_changes(entity='nope')


def test_list_queries_every_audited_entity_with_its_cancellation(list_service, list_repository):
    list_service.list_changes(date_from='desde', date_to='hasta', user=3, change_type='updated')

    calls = {call.args[0] for call in list_repository.get_model.call_args_list}
    assert calls == {config['model'] for config in AUDITED_ENTITIES.values()}
    kwargs = [call.kwargs for call in list_repository.get_changes.call_args_list]
    assert all(
        (k['date_from'], k['date_to'], k['user'], k['change_type'], k['limit']) == ('desde', 'hasta', 3, 'updated', AUDIT_LIST_LIMIT)
        for k in kwargs
    )
    assert {(k['cancel_lookup'], k['cancel_value']) for k in kwargs} >= {
        ('estado_compra', 'ANULADA'),
        ('estado__descripcion', 'ANULADO'),
        (None, None),
    }


def test_list_of_one_entity_only_queries_that_entity(list_service, list_repository):
    list_service.list_changes(entity='buy')

    list_repository.get_model.assert_called_once_with('compra.Compra')
    assert list_repository.get_changes.call_count == 1


def test_list_merges_the_entities_newest_first_up_to_the_limit(list_service, list_repository, monkeypatch):
    monkeypatch.setattr('auditoria.service.AUDIT_LIST_LIMIT', 2)
    per_model = {
        Compra: [_list_record(5, day=10, fecha=datetime.date(2026, 12, 1))],
        Gasto: [_list_record(9, day=12, fecha=datetime.date(2026, 12, 2)), _list_record(3, day=8, fecha=datetime.date(2026, 12, 2))],
    }
    list_repository.get_changes.side_effect = lambda model, **kwargs: per_model.get(model, [])
    monkeypatch.setattr('auditoria.service.AUDITED_ENTITIES', {
        'buy': AUDITED_ENTITIES['buy'], 'expense': AUDITED_ENTITIES['expense'],
    })

    changes = list_service.list_changes()

    assert [(change['entity'], change['change_id']) for change in changes] == [('expense', 9), ('buy', 5)]


def test_list_item_has_the_section_the_record_and_the_type(list_service, list_repository):
    marta = _user('Marta', 'Gómez')
    list_repository.get_changes.return_value = [
        _list_record(41, day=15, user=marta, cancelled=False, id=12, fecha=datetime.date(2026, 12, 5)),
    ]

    change = list_service.list_changes(entity='buy')[0]

    assert change == {
        'id': 'buy-41',
        'change_id': 41,
        'date': _date(15),
        'user': 'Marta Gómez',
        'entity': 'buy',
        'entity_label': 'Compras',
        'record_id': 12,
        'record_label': 'Compra N.º 12 del 05/12/2026',
        'type': 'updated',
        'type_label': 'Modificación',
    }


@pytest.mark.parametrize('history_type, cancelled, expected', [
    ('+', False, ('created', 'Alta')),
    ('~', False, ('updated', 'Modificación')),
    ('~', True, ('cancelled', 'Anulación')),
    ('-', False, ('deleted', 'Baja')),
])
def test_list_item_type(list_service, list_repository, history_type, cancelled, expected):
    list_repository.get_changes.return_value = [
        _list_record(1, day=1, history_type=history_type, cancelled=cancelled, fecha=datetime.date(2026, 12, 1)),
    ]

    change = list_service.list_changes(entity='buy')[0]

    assert (change['type'], change['type_label']) == expected


def test_list_record_label_without_its_fields_uses_the_section_and_the_id(list_service, list_repository):
    list_repository.get_changes.return_value = [_list_record(1, day=1, id=12, fecha=None)]

    change = list_service.list_changes(entity='expense')[0]

    assert change['record_label'] == 'Gastos · N.º 12'



# ── Nombre de facturas y remitos ───────────────────────────────────────────────

BILL_TYPES = {
    15: mock_bill_type(id=15, descripcion='Factura A', abreviatura='A', codigo_afip=1),
    20: mock_bill_type(id=20, descripcion='Remito', abreviatura='R', codigo_afip=None),
    22: mock_bill_type(id=22, descripcion='Nota de Crédito B', abreviatura='NCB', codigo_afip=8),
}


@pytest.fixture
def bill_repository(list_repository):
    list_repository.get_model.side_effect = lambda label: Factura
    list_repository.get_bill_types.return_value = BILL_TYPES
    return list_repository


@pytest.mark.parametrize('bill_type_id, number, expected', [
    (15, 3, 'Factura A00000003 del 31/12/2026'),
    (22, 1, 'Nota de Crédito NCB00000001 del 31/12/2026'),
    (20, 15, 'Remito N.º 15 del 31/12/2026'),
])
def test_bill_is_named_by_its_type_and_number_not_by_its_id(list_service, bill_repository, bill_type_id, number, expected):
    bill_repository.get_changes.return_value = [
        _list_record(1, day=31, id=36, tipo_factura_id=bill_type_id, numero_comprobante=number, fecha=datetime.date(2026, 12, 31)),
    ]

    change = list_service.list_changes(entity='bill')[0]

    assert change['record_label'] == expected


def test_bill_without_number_uses_its_id(list_service, bill_repository):
    bill_repository.get_changes.return_value = [
        _list_record(1, day=31, id=36, tipo_factura_id=20, numero_comprobante=None, fecha=datetime.date(2026, 12, 31)),
    ]

    change = list_service.list_changes(entity='bill')[0]

    assert change['record_label'] == 'Remito N.º 36 del 31/12/2026'


def test_bill_types_are_read_once_for_the_whole_list(list_service, bill_repository):
    bill_repository.get_changes.return_value = [
        _list_record(index, day=31, id=index, tipo_factura_id=15, numero_comprobante=index, fecha=datetime.date(2026, 12, 31))
        for index in range(1, 4)
    ]

    list_service.list_changes(entity='bill')

    bill_repository.get_bill_types.assert_called_once()


def test_bill_with_an_unknown_type_uses_the_section_and_the_id(list_service, bill_repository):
    bill_repository.get_changes.return_value = [
        _list_record(1, day=31, id=36, tipo_factura_id=99, numero_comprobante=3, fecha=datetime.date(2026, 12, 31)),
    ]

    change = list_service.list_changes(entity='bill')[0]

    assert change['record_label'] == 'Facturas · N.º 36'


def test_trail_has_the_section_and_the_name_of_the_record_as_it_is_now(service, repository):
    repository.get_history.return_value = [
        _record(1, '+', day=1, id=7, fecha_pago=datetime.date(2026, 12, 1)),
        _record(2, '~', day=2, id=7, fecha_pago=datetime.date(2026, 12, 2)),
    ]

    trail = service.get_audit_trail('purchase-payment', 7)

    assert trail['entity_label'] == 'Pagos de compras'
    assert trail['record_label'] == 'Pago N.º 7 del 02/12/2026'


def test_trail_of_a_record_without_history_has_no_record_name(service, repository):
    repository.get_history.return_value = []

    trail = service.get_audit_trail('purchase-payment', 7)

    assert trail['record_label'] is None



# ── Versión inicial (registros anteriores a la auditoría) ──────────────────────

BASELINE = 'Estado al iniciar la auditoría'


def test_baseline_is_not_a_change_but_the_base_of_the_first_one(service, repository):
    repository.get_history.return_value = [
        _record(1, '+', day=1, reason=BASELINE, importe_abonado=Decimal('1000.00')),
        _record(2, '~', day=2, user=_user('Juan', 'Pérez'), importe_abonado=Decimal('1500.00')),
    ]

    trail = service.get_audit_trail('purchase-payment', 7)

    assert trail['created_by'] is None and trail['created_at'] is None
    assert [(c['id'], c['type'], c['first_recorded']) for c in trail['changes']] == [(2, 'updated', False)]
    assert trail['changes'][0]['fields'] == [
        {'field': 'importe_abonado', 'label': 'Importe abonado', 'old': '$1.000,00', 'new': '$1.500,00'},
    ]


def test_record_already_cancelled_at_the_baseline_has_no_cancellation(service, repository):
    repository.get_history.return_value = [
        _record(1, '+', day=1, reason=BASELINE, estado_pago='ANULADO'),
    ]

    trail = service.get_audit_trail('purchase-payment', 7)

    assert trail['cancelled_by'] is None and trail['changes'] == []


def test_first_change_without_baseline_is_marked_as_first_recorded(service, repository):
    repository.get_history.return_value = [
        _record(1, '~', day=1, user=_user('Juan', 'Pérez')),
        _record(2, '~', day=2, user=_user('Juan', 'Pérez'), importe_abonado=Decimal('1500.00')),
    ]

    changes = service.get_audit_trail('purchase-payment', 7)['changes']

    assert [(c['id'], c['first_recorded'], c['fields'] == []) for c in changes] == [(2, False, False), (1, True, True)]


def test_check_state_shows_the_text_of_its_screens(service, repository):
    repository.get_model.return_value = Cheque
    repository.get_history.return_value = [
        _check_record(1, '+', day=1, state=_RelatedRecord('EN_CARTERA')),
        _check_record(2, '~', day=2, state=_RelatedRecord('DEPOSITADO')),
    ]

    field = service.get_audit_trail('checks', 7)['changes'][0]['fields'][0]

    assert (field['old'], field['new']) == ('En cartera', 'Depositado')
