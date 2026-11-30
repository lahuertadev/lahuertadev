from .models import TipoGasto
from .interfaces import IExpenseTypeRepository

class ExpenseTypeRepository(IExpenseTypeRepository):

    def get_all_expense_types(self):
        return TipoGasto.objects.all()

    def get_expense_type_by_id(self, id):
        return TipoGasto.objects.filter(id=id).first()

    def create_expense_type(self, data):
        expense_type = TipoGasto(**data)
        expense_type.save()
        return expense_type

    def modify_expense_type(self, expense_type, data):
        expense_type.descripcion = data.get('descripcion', expense_type.descripcion)
        expense_type.save()
        return expense_type

    def destroy_expense_type(self, expense_type):
        expense_type.delete()
