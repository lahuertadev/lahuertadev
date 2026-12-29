from rest_framework import serializers
from rest_framework.validators import UniqueValidator
from core.mixins import CapitalizedFieldsMixin
from .models import Banco


class BankCreateSerializer(CapitalizedFieldsMixin, serializers.ModelSerializer):
    '''
    DTO para la creación de bancos.
    '''
    capitalized_fields = ('descripcion',)

    class Meta:
        model = Banco
        fields = ['descripcion']
        extra_kwargs = {
            'descripcion': {
                'validators': [UniqueValidator(queryset=Banco.objects.all(), message='Ya existe un banco con esa descripción.')],
            },
        }


class BankUpdateSerializer(CapitalizedFieldsMixin, serializers.ModelSerializer):
    '''
    DTO para la modificación de bancos.
    '''
    capitalized_fields = ('descripcion',)

    class Meta:
        model = Banco
        fields = ['descripcion']
        extra_kwargs = {
            'descripcion': {
                'validators': [UniqueValidator(queryset=Banco.objects.all(), message='Ya existe un banco con esa descripción.')],
            },
        }


class BankSerializer(serializers.ModelSerializer):
    '''
    DTO de respuesta del banco.
    '''
    class Meta:
        model = Banco
        fields = ['id', 'descripcion']