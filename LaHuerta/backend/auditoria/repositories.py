from django.apps import apps
from django.db.models import BooleanField, Case, F, OuterRef, Q, Subquery, Value, When
from .constants import BASELINE_CHANGE_REASON, HISTORY_TYPE_CREATED, HISTORY_TYPE_DELETED, HISTORY_TYPE_UPDATED
from .interfaces import IAuditRepository


class AuditRepository(IAuditRepository):
    '''Lectura del historial de auditoría que django-simple-history guarda de cada modelo auditado.'''

    def get_model(self, model_label):
        return apps.get_model(model_label)

    def record_exists(self, model, pk):
        return model._default_manager.filter(pk=pk).exists()

    def get_bill_types(self):
        '''Los tipos de comprobante por id, para nombrar las facturas y los remitos (es un catálogo chico).'''
        return {bill_type.id: bill_type for bill_type in apps.get_model('tipo_factura.TipoFactura').objects.all()}

    def get_history(self, model, pk):
        '''Versiones del registro, de la más vieja a la más nueva, con el usuario que hizo cada cambio.'''
        return list(
            model.history
            .filter(**{model._meta.pk.attname: pk})
            .select_related('history_user')
            .order_by('history_date', 'history_id')
        )

    def get_changes(self, model, date_from=None, date_to=None, user=None, change_type=None,
                    cancel_lookup=None, cancel_value=None, limit=None):
        '''
        Cambios de un modelo auditado, del más nuevo al más viejo, para el listado general.
        Si el modelo se anula (cancel_lookup), cada versión trae audit_cancelled: True si es la
        modificación que lo dejó anulado (el estado pasa a cancel_value y la versión anterior no lo
        tenía). La versión anterior sale de una subconsulta, en la misma consulta.
        '''
        # La versión inicial no es un cambio: no se lista, pero sí cuenta como versión anterior.
        queryset = model.history.select_related('history_user').exclude(history_change_reason=BASELINE_CHANGE_REASON)

        if cancel_lookup:
            pk_field = model._meta.pk.attname
            previous_state = (
                model.history
                .filter(**{pk_field: OuterRef(pk_field)})
                .filter(
                    Q(history_date__lt=OuterRef('history_date'))
                    | Q(history_date=OuterRef('history_date'), history_id__lt=OuterRef('history_id'))
                )
                .order_by('-history_date', '-history_id')
                .values(cancel_lookup)[:1]
            )
            queryset = queryset.annotate(
                audit_previous_state=Subquery(previous_state),
                audit_cancelled=Case(
                    When(audit_previous_state=cancel_value, then=Value(False)),
                    When(Q(history_type=HISTORY_TYPE_UPDATED) & Q(**{cancel_lookup: cancel_value}), then=Value(True)),
                    default=Value(False),
                    output_field=BooleanField(),
                ),
            )

        if date_from:
            queryset = queryset.filter(history_date__date__gte=date_from)
        if date_to:
            queryset = queryset.filter(history_date__date__lte=date_to)
        if user:
            queryset = queryset.filter(history_user_id=user)

        if change_type == 'created':
            queryset = queryset.filter(history_type=HISTORY_TYPE_CREATED)
        elif change_type == 'deleted':
            queryset = queryset.filter(history_type=HISTORY_TYPE_DELETED)
        elif change_type == 'updated':
            queryset = queryset.filter(history_type=HISTORY_TYPE_UPDATED)
            if cancel_lookup:
                queryset = queryset.filter(audit_cancelled=False)
        elif change_type == 'cancelled':
            if not cancel_lookup:
                return []
            queryset = queryset.filter(audit_cancelled=True)

        queryset = queryset.order_by('-history_date', '-history_id')
        if limit:
            queryset = queryset[:limit]
        return list(queryset)
