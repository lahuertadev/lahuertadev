from rest_framework import serializers
from rest_framework.validators import UniqueValidator
from .models import TipoGasto

class ExpenseTypeSerializer(serializers.ModelSerializer):
    '''
    DTO
    '''
    class Meta:
        model = TipoGasto
        fields = ['id', 'descripcion', 'is_system']
        read_only_fields = ['is_system']
        extra_kwargs = {
            'descripcion': {
                'validators': [UniqueValidator(queryset=TipoGasto.objects.all(), message='Ya existe un tipo de gasto con esa descripción.')],
            },
        }
