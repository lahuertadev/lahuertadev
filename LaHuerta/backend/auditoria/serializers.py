from rest_framework import serializers
from .constants import AUDITED_ENTITIES, FILTER_CHANGE_TYPES


class AuditFieldChangeSerializer(serializers.Serializer):
    field = serializers.CharField()
    label = serializers.CharField()
    old = serializers.CharField(allow_null=True)
    new = serializers.CharField(allow_null=True)


class AuditChangeSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    date = serializers.DateTimeField()
    user = serializers.CharField(allow_null=True)
    type = serializers.CharField()
    type_label = serializers.CharField()
    reason = serializers.CharField(allow_null=True)
    first_recorded = serializers.BooleanField()
    fields = AuditFieldChangeSerializer(many=True)


class AuditTrailSerializer(serializers.Serializer):
    entity_label = serializers.CharField()
    record_label = serializers.CharField(allow_null=True)
    created_by = serializers.CharField(allow_null=True)
    created_at = serializers.DateTimeField(allow_null=True)
    updated_by = serializers.CharField(allow_null=True)
    updated_at = serializers.DateTimeField(allow_null=True)
    cancelled_by = serializers.CharField(allow_null=True)
    cancelled_at = serializers.DateTimeField(allow_null=True)
    changes = AuditChangeSerializer(many=True)


class AuditListQueryParamsSerializer(serializers.Serializer):
    fecha_desde = serializers.DateField(required=False)
    fecha_hasta = serializers.DateField(required=False)
    usuario = serializers.IntegerField(required=False, min_value=1)
    seccion = serializers.ChoiceField(choices=list(AUDITED_ENTITIES), required=False)
    tipo = serializers.ChoiceField(choices=FILTER_CHANGE_TYPES, required=False)

    def validate(self, data):
        date_from, date_to = data.get('fecha_desde'), data.get('fecha_hasta')
        if date_from and date_to and date_from > date_to:
            raise serializers.ValidationError({'fecha_hasta': 'La fecha hasta no puede ser anterior a la fecha desde.'})
        return data


class AuditListItemSerializer(serializers.Serializer):
    id = serializers.CharField()
    change_id = serializers.IntegerField()
    date = serializers.DateTimeField()
    user = serializers.CharField(allow_null=True)
    entity = serializers.CharField()
    entity_label = serializers.CharField()
    record_id = serializers.IntegerField()
    record_label = serializers.CharField()
    type = serializers.CharField()
    type_label = serializers.CharField()
