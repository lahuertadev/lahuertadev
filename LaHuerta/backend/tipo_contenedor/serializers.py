from rest_framework import serializers
from rest_framework.validators import UniqueValidator
from core.mixins import CapitalizedFieldsMixin
from .models import TipoContenedor

class ContainerTypeSerializer(CapitalizedFieldsMixin, serializers.ModelSerializer):
    '''
    DTO
    '''
    capitalized_fields = ('descripcion',)

    class Meta:
        model = TipoContenedor
        fields = [
            'id',
            'descripcion',
            'abreviacion',
            'requiere_vacio',
            'is_system',
        ]
        read_only_fields = ['is_system']
        extra_kwargs = {
            'descripcion': {
                'validators': [UniqueValidator(queryset=TipoContenedor.objects.all(), message='Ya existe un tipo de contenedor con esa descripción.')],
            },
            'abreviacion': {'required': True},
        }
