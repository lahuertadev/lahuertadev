import datetime
import pytest
from decimal import Decimal

from auditoria.repositories import AuditRepository
from cheque.models import Cheque
from compra.constants import BuyState
from compra.models import Compra
from core.tests.factories import make_bill_type, make_check, make_check_state, make_expense, make_purchase, make_user
from gasto.models import Gasto


@pytest.mark.django_db
class TestAuditRepository:

    def setup_method(self):
        self.repo = AuditRepository()

    def test_get_model_resolves_the_label(self):
        assert self.repo.get_model('gasto.Gasto') is Gasto

    def test_get_bill_types_by_id(self):
        delivery_note_type = make_bill_type(descripcion='Remito', codigo_afip=None)

        bill_types = self.repo.get_bill_types()

        assert bill_types[delivery_note_type.id] == delivery_note_type

    def test_record_exists(self):
        expense = make_expense()

        assert self.repo.record_exists(Gasto, expense.id) is True
        assert self.repo.record_exists(Gasto, 99999) is False

    def test_get_history_returns_the_versions_oldest_first_with_their_user(self):
        user = make_user(first_name='Marta', last_name='Gómez')
        expense = make_expense(importe=Decimal('1000.00'))
        expense.importe = Decimal('1500.00')
        expense._history_user = user
        expense.save()

        history = self.repo.get_history(Gasto, expense.id)

        assert [(record.history_type, record.importe) for record in history] == [
            ('+', Decimal('1000.00')),
            ('~', Decimal('1500.00')),
        ]
        assert history[0].history_user is None
        assert history[1].history_user == user

    def test_get_history_keeps_the_versions_of_a_deleted_record(self):
        expense = make_expense()
        expense_id = expense.id
        expense.delete()

        history = self.repo.get_history(Gasto, expense_id)

        assert [record.history_type for record in history] == ['+', '-']

    def test_get_history_only_returns_the_record_versions(self):
        expense = make_expense()
        make_expense()

        assert len(self.repo.get_history(Gasto, expense.id)) == 1

    def test_get_history_of_a_record_without_history_is_empty(self):
        assert self.repo.get_history(Gasto, 99999) == []


def _at(day):
    return datetime.datetime(2026, 12, day, 12, 0, tzinfo=datetime.timezone.utc)


def _set_last_version_date(model, pk, day):
    last = model.history.filter(id=pk).latest('history_date', 'history_id')
    model.history.filter(history_id=last.history_id).update(history_date=_at(day))


def _purchase_changes(repo, **filters):
    return repo.get_changes(
        Compra, cancel_lookup='estado_compra', cancel_value=BuyState.ANULADA, **filters,
    )


@pytest.mark.django_db
class TestAuditRepositoryGetChanges:

    def setup_method(self):
        self.repo = AuditRepository()

    def test_returns_the_versions_newest_first(self):
        expense = make_expense(importe=Decimal('1000.00'))
        expense.importe = Decimal('1500.00')
        expense.save()

        changes = self.repo.get_changes(Gasto)

        assert [(change.history_type, change.importe) for change in changes] == [
            ('~', Decimal('1500.00')),
            ('+', Decimal('1000.00')),
        ]

    def test_limit_keeps_the_newest(self):
        expense = make_expense()
        expense.save()
        expense.save()

        changes = self.repo.get_changes(Gasto, limit=2)

        assert [change.history_type for change in changes] == ['~', '~']

    def test_filters_by_date_range_including_both_days(self):
        expenses = [make_expense() for _ in range(3)]
        for expense, day in zip(expenses, (1, 10, 20)):
            _set_last_version_date(Gasto, expense.id, day)

        changes = self.repo.get_changes(Gasto, date_from=datetime.date(2026, 12, 10), date_to=datetime.date(2026, 12, 20))

        assert sorted(change.id for change in changes) == sorted([expenses[1].id, expenses[2].id])

    def test_filters_by_user(self):
        marta = make_user()
        expense = make_expense()
        expense._history_user = marta
        expense.save()

        changes = self.repo.get_changes(Gasto, user=marta.id)

        assert [(change.history_type, change.history_user) for change in changes] == [('~', marta)]

    def test_filters_creations_and_deletions(self):
        expense = make_expense()
        expense.save()
        expense.delete()

        assert [c.history_type for c in self.repo.get_changes(Gasto, change_type='created')] == ['+']
        assert [c.history_type for c in self.repo.get_changes(Gasto, change_type='deleted')] == ['-']
        assert [c.history_type for c in self.repo.get_changes(Gasto, change_type='updated')] == ['~']

    def test_marks_the_modification_that_cancelled_the_record(self):
        buy = make_purchase()
        buy.estado_compra = BuyState.ANULADA
        buy.save()
        buy.save()

        changes = _purchase_changes(self.repo)

        assert [(change.history_type, change.audit_cancelled) for change in changes] == [
            ('~', False),
            ('~', True),
            ('+', False),
        ]

    def test_cancelled_filter_only_returns_the_cancellations(self):
        buy = make_purchase()
        buy.estado_compra = BuyState.ANULADA
        buy.save()
        buy.estado_compra = BuyState.VIGENTE
        buy.save()
        buy.estado_compra = BuyState.ANULADA
        buy.save()

        changes = _purchase_changes(self.repo, change_type='cancelled')

        assert len(changes) == 2
        assert all(change.estado_compra == BuyState.ANULADA for change in changes)

    def test_updated_filter_leaves_out_the_cancellations(self):
        buy = make_purchase(importe=Decimal('1000.00'))
        buy.importe = Decimal('1200.00')
        buy.save()
        buy.estado_compra = BuyState.ANULADA
        buy.save()

        changes = _purchase_changes(self.repo, change_type='updated')

        assert [change.importe for change in changes] == [Decimal('1200.00')]

    def test_cancellation_of_a_foreign_key_state_compares_its_description(self):
        cancelled = make_check_state(descripcion='ANULADO')
        check = make_check()
        check.estado = cancelled
        check.save()

        changes = self.repo.get_changes(
            Cheque, change_type='cancelled', cancel_lookup='estado__descripcion', cancel_value='ANULADO',
        )

        assert [(change.id, change.history_type) for change in changes] == [(check.id, '~')]

    def test_cancelled_filter_of_a_model_without_cancellation_is_empty(self):
        make_expense()

        assert self.repo.get_changes(Gasto, change_type='cancelled') == []


BASELINE = 'Estado al iniciar la auditoría'


@pytest.mark.django_db
class TestAuditRepositoryBaseline:

    def setup_method(self):
        self.repo = AuditRepository()

    def test_get_changes_leaves_out_the_baseline(self):
        expense = make_expense()
        Gasto.history.filter(id=expense.id).update(history_change_reason=BASELINE)
        expense.save()

        assert [change.history_type for change in self.repo.get_changes(Gasto)] == ['~']

    def test_cancellation_compares_with_the_baseline(self):
        buy = make_purchase()
        Compra.history.filter(id=buy.id).update(history_change_reason=BASELINE)
        buy.estado_compra = BuyState.ANULADA
        buy.save()

        changes = _purchase_changes(self.repo, change_type='cancelled')

        assert [(change.id, change.history_type) for change in changes] == [(buy.id, '~')]
