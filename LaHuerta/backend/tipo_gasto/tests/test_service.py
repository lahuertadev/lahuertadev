import pytest
from unittest.mock import Mock

from tipo_gasto.service import ExpenseTypeService
from tipo_gasto.exceptions import ExpenseTypeHasExpensesException
from core.tests.mocks import mock_expense_type


def _build_service(has_expenses=False):
    expense_type_repository = Mock()
    expense_repository = Mock()
    expense_repository.verify_expenses_with_expense_type_id.return_value = has_expenses
    return ExpenseTypeService(
        expense_type_repository=expense_type_repository,
        expense_repository=expense_repository,
    )


# ------------------------- DELETE --------------------------
def test_delete_without_expenses_destroys():
    service = _build_service()
    expense_type = mock_expense_type(id=1)

    service.delete_expense_type(expense_type)

    service.expense_repository.verify_expenses_with_expense_type_id.assert_called_once_with(1)
    service.expense_type_repository.destroy_expense_type.assert_called_once_with(expense_type)


def test_delete_with_expenses_raises():
    service = _build_service(has_expenses=True)
    expense_type = mock_expense_type(id=1)

    with pytest.raises(ExpenseTypeHasExpensesException):
        service.delete_expense_type(expense_type)

    service.expense_type_repository.destroy_expense_type.assert_not_called()
