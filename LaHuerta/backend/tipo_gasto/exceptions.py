class ExpenseTypeHasExpensesException(Exception):
    '''
    Lanzada cuando el tipo de gasto tiene gastos cargados.
    '''
    pass

class ExpenseTypeNotFoundException(Exception):
    '''
    Lanzada cuando no se encuentra el tipo de gasto.
    '''
    pass
