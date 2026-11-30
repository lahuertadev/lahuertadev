import pytest

from gasto.repositories import ExpenseRepository
from core.tests.factories import make_expense, make_expense_type


@pytest.mark.django_db
class TestExpenseRepository:
    def setup_method(self):
        self.repository = ExpenseRepository()

    # ------------------- VERIFY BY EXPENSE TYPE ----------------
    def test_verify_expenses_with_expense_type_id_true(self):
        expense = make_expense()

        assert self.repository.verify_expenses_with_expense_type_id(expense.tipo_gasto_id) is True

    def test_verify_expenses_with_expense_type_id_false(self):
        expense_type = make_expense_type()
        make_expense()

        assert self.repository.verify_expenses_with_expense_type_id(expense_type.id) is False
