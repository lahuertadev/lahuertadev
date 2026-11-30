from .repositories import ExpenseTypeRepository
from .interfaces import IExpenseTypeRepository
from .service import ExpenseTypeService

from gasto.repositories import ExpenseRepository
from gasto.interfaces import IExpenseRepository


def build_expense_type_service(
    expense_type_repository: IExpenseTypeRepository | None = None,
    expense_repository: IExpenseRepository | None = None,
):
    expense_type_repository = expense_type_repository or ExpenseTypeRepository()
    expense_repository = expense_repository or ExpenseRepository()

    return ExpenseTypeService(
        expense_type_repository=expense_type_repository,
        expense_repository=expense_repository,
    )
