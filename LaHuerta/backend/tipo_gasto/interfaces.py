from abc import ABC, abstractmethod

class IExpenseTypeRepository(ABC):
    @abstractmethod
    def get_all_expense_types(self):
        pass

    @abstractmethod
    def get_expense_type_by_id(self, id):
        pass

    @abstractmethod
    def create_expense_type(self, data):
        pass

    @abstractmethod
    def modify_expense_type(self, expense_type, data):
        pass

    @abstractmethod
    def destroy_expense_type(self, expense_type):
        pass
