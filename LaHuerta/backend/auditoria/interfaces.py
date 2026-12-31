from abc import ABC, abstractmethod


class IAuditRepository(ABC):

    @abstractmethod
    def get_model(self, model_label):
        pass

    @abstractmethod
    def record_exists(self, model, pk):
        pass

    @abstractmethod
    def get_history(self, model, pk):
        pass

    @abstractmethod
    def get_bill_types(self):
        pass

    @abstractmethod
    def get_changes(self, model, date_from=None, date_to=None, user=None, change_type=None,
                    cancel_lookup=None, cancel_value=None, limit=None):
        pass
