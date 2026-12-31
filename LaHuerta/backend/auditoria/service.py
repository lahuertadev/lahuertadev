from decimal import Decimal
from django.db import models
from simple_history.models import DeletedObject

from .constants import (
    AUDIT_LIST_LIMIT,
    AUDITED_ENTITIES,
    BASELINE_CHANGE_REASON,
    BOOLEAN_LABELS,
    CHANGE_TYPE_CANCELLED,
    CHANGE_TYPES,
    HISTORY_TYPE_CREATED,
    HISTORY_TYPE_UPDATED,
    VALUE_LABELS,
)
from .exceptions import AuditEntityNotFoundException, AuditRecordNotFoundException


class AuditService:
    '''
    Auditoría de un registro (DEV-156): quién y cuándo lo dio de alta, lo modificó por última vez y lo
    anuló, y la lista de cambios con el valor anterior y el nuevo de cada campo.
    Lo cargado antes de DEV-156 no tiene historial: esos datos quedan en None ("Sin registro").
    '''

    def __init__(self, audit_repository):
        self.audit_repository = audit_repository
        self._bill_types = None

    def get_audit_trail(self, entity, pk):
        config = AUDITED_ENTITIES.get(entity)
        if not config:
            raise AuditEntityNotFoundException('La entidad no tiene auditoría.')

        model = self.audit_repository.get_model(config['model'])
        records = self.audit_repository.get_history(model, pk)
        if not records and not self.audit_repository.record_exists(model, pk):
            raise AuditRecordNotFoundException('Registro no encontrado.')

        changes = self._build_changes(model, records)
        created = next((change for change in changes if change['type'] == CHANGE_TYPES[HISTORY_TYPE_CREATED][0]), None)
        updated = next((change for change in reversed(changes) if change['type'] == CHANGE_TYPES[HISTORY_TYPE_UPDATED][0]), None)
        cancelled = self._find_cancellation(records, config.get('cancel_field'), config.get('cancel_value'))

        return {
            'entity_label': config['label'],
            'record_label': self._record_label(config, records[-1], pk) if records else None,
            'created_by': created['user'] if created else None,
            'created_at': created['date'] if created else None,
            'updated_by': updated['user'] if updated else None,
            'updated_at': updated['date'] if updated else None,
            'cancelled_by': self._user_name(cancelled.history_user) if cancelled else None,
            'cancelled_at': cancelled.history_date if cancelled else None,
            'changes': list(reversed(changes)),
        }

    def list_changes(self, date_from=None, date_to=None, user=None, entity=None, change_type=None):
        '''
        Listado general de la auditoría: los cambios de todas las entidades auditadas (o de una), del
        más nuevo al más viejo, con los filtros pedidos y hasta AUDIT_LIST_LIMIT cambios. Cada cambio
        trae la sección y el nombre del registro; el detalle de los campos se pide con get_audit_trail.
        '''
        if entity and entity not in AUDITED_ENTITIES:
            raise AuditEntityNotFoundException('La entidad no tiene auditoría.')

        entities = {entity: AUDITED_ENTITIES[entity]} if entity else AUDITED_ENTITIES
        changes = []
        for key, config in entities.items():
            model = self.audit_repository.get_model(config['model'])
            cancel_field = config.get('cancel_field')
            records = self.audit_repository.get_changes(
                model,
                date_from=date_from,
                date_to=date_to,
                user=user,
                change_type=change_type,
                cancel_lookup=config.get('cancel_lookup', cancel_field) if cancel_field else None,
                cancel_value=config.get('cancel_value'),
                limit=AUDIT_LIST_LIMIT,
            )
            changes.extend(self._list_item(key, config, model, record) for record in records)

        changes.sort(key=lambda change: (change['date'], change['change_id']), reverse=True)
        return changes[:AUDIT_LIST_LIMIT]

    def _list_item(self, entity, config, model, record):
        if getattr(record, 'audit_cancelled', False):
            change_type, type_label = CHANGE_TYPE_CANCELLED
        else:
            change_type, type_label = CHANGE_TYPES[record.history_type]
        record_id = getattr(record, model._meta.pk.attname)
        return {
            'id': f'{entity}-{record.history_id}',
            'change_id': record.history_id,
            'date': record.history_date,
            'user': self._user_name(record.history_user),
            'entity': entity,
            'entity_label': config['label'],
            'record_id': record_id,
            'record_label': self._record_label(config, record, record_id),
            'type': change_type,
            'type_label': type_label,
        }

    def _record_label(self, config, record, record_id):
        '''El nombre del registro con los campos de la propia versión; si falta alguno, la sección y el id.'''
        try:
            if config.get('record_label_builder') == 'bill':
                return self._bill_record_label(record)
            return config['record_label'].format(**record.__dict__)
        except (KeyError, ValueError, TypeError, AttributeError):
            return f"{config['label']} · N.º {record_id}"

    def _bill_record_label(self, record):
        '''
        Factura o nota con su número de ARCA, como en el listado de Facturación ("Factura A00000003",
        "Nota de Crédito NCB00000001"); un remito (o cualquier comprobante que no se emite en ARCA), con
        su número de remito ("Remito N.º 15"). El tipo sale del catálogo, que se lee una sola vez.
        '''
        if self._bill_types is None:
            self._bill_types = self.audit_repository.get_bill_types()
        bill_type = self._bill_types[record.tipo_factura_id]
        number = record.numero_comprobante or record.id
        date = f'{record.fecha:%d/%m/%Y}'
        if bill_type.codigo_afip is None:
            return f'{bill_type.descripcion} N.º {number} del {date}'
        # "Factura A" → "Factura", "Nota de Crédito B" → "Nota de Crédito": la letra ya va en el número.
        kind = bill_type.descripcion.rsplit(' ', 1)[0]
        return f'{kind} {bill_type.abreviatura}{number:08d} del {date}'

    def _build_changes(self, model, records):
        '''
        Cambios de la más vieja a la más nueva. Una modificación sin diferencias con la versión anterior
        (un guardado que no cambió nada) no se lista. La versión inicial (BASELINE_CHANGE_REASON) tampoco:
        es solo la base para comparar el primer cambio real. La primera versión de un registro anterior a
        DEV-156 que no tiene versión inicial es una modificación sin versión anterior: se lista sin el
        detalle de los campos y con first_recorded en True.
        '''
        changes = []
        previous = None
        for record in records:
            if self._is_baseline(record):
                previous = record
                continue

            fields = []
            if record.history_type == HISTORY_TYPE_UPDATED and previous is not None:
                delta = record.diff_against(previous, foreign_keys_are_objs=True)
                fields = [self._field_change(model, change) for change in delta.changes]
                if not fields:
                    previous = record
                    continue

            change_type, type_label = CHANGE_TYPES[record.history_type]
            changes.append({
                'id': record.history_id,
                'date': record.history_date,
                'user': self._user_name(record.history_user),
                'type': change_type,
                'type_label': type_label,
                'reason': record.history_change_reason or None,
                'first_recorded': record.history_type == HISTORY_TYPE_UPDATED and previous is None,
                'fields': fields,
            })
            previous = record
        return changes

    @staticmethod
    def _is_baseline(record):
        return record.history_change_reason == BASELINE_CHANGE_REASON

    def _find_cancellation(self, records, cancel_field, cancel_value):
        '''
        La versión en la que el registro pasó a anulado, si sigue anulado. Se compara el texto del valor
        para que también sirva con un estado que es FK (el __str__ de EstadoCheque es su descripción).
        '''
        if not cancel_field:
            return None

        cancellation = None
        was_cancelled = False
        for record in records:
            value = getattr(record, cancel_field)
            is_cancelled = value is not None and str(value) == str(cancel_value)
            # Un registro que ya estaba anulado en la versión inicial se anuló antes de la auditoría.
            if is_cancelled and not was_cancelled and not self._is_baseline(record):
                cancellation = record
            elif not is_cancelled:
                cancellation = None
            was_cancelled = is_cancelled
        return cancellation

    def _field_change(self, model, change):
        field = model._meta.get_field(change.field)
        value_labels = VALUE_LABELS.get(model._meta.label, {}).get(change.field, {})
        return {
            'field': change.field,
            'label': self._field_label(field),
            'old': self._labelled(value_labels, self._display_value(field, change.old)),
            'new': self._labelled(value_labels, self._display_value(field, change.new)),
        }

    @staticmethod
    def _labelled(value_labels, value):
        return value_labels.get(value, value)

    @staticmethod
    def _field_label(field):
        label = str(field.verbose_name)
        return label[:1].upper() + label[1:]

    @staticmethod
    def _display_value(field, value):
        '''El valor como lo ve el usuario: la etiqueta de una opción, Sí/No, el nombre de una relación.'''
        if value is None or value == '':
            return None
        if isinstance(value, DeletedObject):
            return f'Registro borrado (id {value.pk})'
        if field.choices:
            return str(dict(field.flatchoices).get(value, value))
        if isinstance(field, models.BooleanField):
            return BOOLEAN_LABELS[bool(value)]
        if hasattr(value, 'isoformat'):
            return value.isoformat()
        if isinstance(field, models.DecimalField):
            return AuditService._format_amount(value)
        return str(value)

    @staticmethod
    def _format_amount(value):
        '''
        Importe como en el resto del sistema: $2.100.000,00. En las entidades auditadas todos los
        campos decimales son importes (total, importe, cuenta corriente, seña).
        '''
        amount = Decimal(str(value))
        digits = f'{abs(amount):,.2f}'.translate(str.maketrans(',.', '.,'))
        return f"{'-' if amount < 0 else ''}${digits}"

    @staticmethod
    def _user_name(user):
        if user is None:
            return None
        return user.get_full_name() or user.username
