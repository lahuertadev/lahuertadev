from rest_framework import serializers
from rest_framework.validators import UniqueValidator
from core.mixins import CapitalizedFieldsMixin
from .models import Mercado


class MarketCreateSerializer(CapitalizedFieldsMixin, serializers.ModelSerializer):
    '''
    DTO para la creación de mercados.
    '''
    address_fields = ('descripcion',)

    class Meta:
        model = Mercado
        fields = ['descripcion']
        extra_kwargs = {
            'descripcion': {
                'validators': [UniqueValidator(queryset=Mercado.objects.all(), message='Ya existe un mercado con esa descripción.')],
            },
        }


class MarketUpdateSerializer(CapitalizedFieldsMixin, serializers.ModelSerializer):
    '''
    DTO para la modificación de mercados.
    '''
    address_fields = ('descripcion',)

    class Meta:
        model = Mercado
        fields = ['descripcion']
        extra_kwargs = {
            'descripcion': {
                'validators': [UniqueValidator(queryset=Mercado.objects.all(), message='Ya existe un mercado con esa descripción.')],
            },
        }


class MarketSerializer(serializers.ModelSerializer):
    '''
    DTO de respuesta del mercado.
    '''
    class Meta:
        model = Mercado
        fields = ['id', 'descripcion', 'is_system']
        read_only_fields = ['is_system']
