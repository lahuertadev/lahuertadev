from abc import ABC, abstractmethod


class ISupplierRepository(ABC):

    @abstractmethod
    def get_all_suppliers(self, searchQuery=None, mercado=None):
        pass

    @abstractmethod
    def get_supplier_by_id(self, id):
        pass

    @abstractmethod
    def create_supplier(self, data):
        pass

    @abstractmethod
    def modify_supplier(self, supplier, data):
        pass

    @abstractmethod
    def delete_supplier(self, supplier):
        pass

    @abstractmethod
    def get_related_records(self, supplier):
        pass


class ISupplierAccountRepository(ABC):

    @abstractmethod
    def lock_balance(self, supplier):
        pass

    @abstractmethod
    def save_balance(self, supplier):
        pass

    @abstractmethod
    def create_movement(self, supplier, movement_type, amount, previous_balance, new_balance, date, **origin):
        pass

    @abstractmethod
    def get_by_buy(self, buy):
        pass

    @abstractmethod
    def get_by_purchase_payment(self, payment):
        pass
