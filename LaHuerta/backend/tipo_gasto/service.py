from .interfaces import IExpenseTypeRepository
from .exceptions import ExpenseTypeHasExpensesException
from gasto.interfaces import IExpenseRepository


class ExpenseTypeService:

    def __init__(
        self,
        expense_type_repository: IExpenseTypeRepository,
        expense_repository: IExpenseRepository,
    ):
        self.expense_type_repository = expense_type_repository
        self.expense_repository = expense_repository

    def delete_expense_type(self, expense_type):
        '''
        Elimina un tipo de gasto si no tiene gastos cargados: borrarlo borraría también sus gastos.
        '''
        if self.expense_repository.verify_expenses_with_expense_type_id(expense_type.id):
            raise ExpenseTypeHasExpensesException('El tipo de gasto seleccionado tiene gastos cargados')

        self.expense_type_repository.destroy_expense_type(expense_type)
