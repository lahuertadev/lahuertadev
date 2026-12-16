from django.apps import apps
from .interfaces import IAuditRepository


class AuditRepository(IAuditRepository):
    '''Lectura del historial de auditoría que django-simple-history guarda de cada modelo auditado.'''

    def get_model(self, model_label):
        return apps.get_model(model_label)

    def record_exists(self, model, pk):
        return model._default_manager.filter(pk=pk).exists()

    def get_history(self, model, pk):
        '''Versiones del registro, de la más vieja a la más nueva, con el usuario que hizo cada cambio.'''
        return list(
            model.history
            .filter(**{model._meta.pk.attname: pk})
            .select_related('history_user')
            .order_by('history_date', 'history_id')
        )
