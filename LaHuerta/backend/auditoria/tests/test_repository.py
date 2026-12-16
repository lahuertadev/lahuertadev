import pytest
from decimal import Decimal

from auditoria.repositories import AuditRepository
from core.tests.factories import make_expense, make_user
from gasto.models import Gasto


@pytest.mark.django_db
class TestAuditRepository:

    def setup_method(self):
        self.repo = AuditRepository()

    def test_get_model_resolves_the_label(self):
        assert self.repo.get_model('gasto.Gasto') is Gasto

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
