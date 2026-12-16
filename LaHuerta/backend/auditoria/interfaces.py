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
