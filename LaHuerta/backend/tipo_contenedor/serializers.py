from rest_framework import serializers
from rest_framework.validators import UniqueValidator
from .models import TipoContenedor

class ContainerTypeSerializer(serializers.ModelSerializer):
    '''
    DTO
    '''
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
