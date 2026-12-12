from rest_framework import serializers
from core.mixins import CapitalizedFieldsMixin
from .models import Cliente, Direccion
from tipo_condicion_iva.models import TipoCondicionIva
from lista_precios.models import ListaPrecios
from tipo_condicion_iva.serializers import ConditionIvaTypeSerializer
from lista_precios.serializers import PricesListSerializer
from contacto.serializers import ContactSerializer, validate_contacts
from .constants import (
    ClientState,
    STREET_MAX_LENGTH,
    FLOOR_MAX_LENGTH,
    REFERENCE_MAX_LENGTH,
    PLACE_NAME_MAX_LENGTH,
    FORMATTED_ADDRESS_MAX_LENGTH,
    COORDINATE_MAX_DIGITS,
    COORDINATE_DECIMAL_PLACES,
    OPTIONAL_ADDRESS_FIELDS,
)


class AddressSerializer(CapitalizedFieldsMixin, serializers.ModelSerializer):
    '''
    Dirección del cliente. Lo escrito a mano se normaliza (mayúsculas y abreviaturas);
    lo que viene de Google (con place_id) ya llega bien, salvo el piso/depto, que es manual.
    '''
    # Lo escrito a mano se normaliza como un domicilio, también la localidad, el partido y la
    # provincia: abreviaturas ("gral" -> "Gral.") y conectores en minúscula ("Tres de Febrero").
    manual_address_fields = ('calle', 'piso_depto', 'localidad', 'partido', 'provincia')
    google_address_fields = ('piso_depto',)

    calle = serializers.CharField(max_length=STREET_MAX_LENGTH, error_messages={
        'blank': 'La calle es obligatoria.',
        'required': 'La calle es obligatoria.',
    })
    localidad = serializers.CharField(max_length=PLACE_NAME_MAX_LENGTH, error_messages={
        'blank': 'La localidad es obligatoria.',
        'required': 'La localidad es obligatoria.',
    })
    provincia = serializers.CharField(max_length=PLACE_NAME_MAX_LENGTH, error_messages={
        'blank': 'La provincia es obligatoria.',
        'required': 'La provincia es obligatoria.',
    })
    direccion_formateada = serializers.CharField(
        max_length=FORMATTED_ADDRESS_MAX_LENGTH,
        required=False,
        allow_blank=True,
    )
    latitud = serializers.DecimalField(
        max_digits=COORDINATE_MAX_DIGITS, decimal_places=COORDINATE_DECIMAL_PLACES,
        min_value=-90, max_value=90, required=False, allow_null=True,
    )
    longitud = serializers.DecimalField(
        max_digits=COORDINATE_MAX_DIGITS, decimal_places=COORDINATE_DECIMAL_PLACES,
        min_value=-180, max_value=180, required=False, allow_null=True,
    )

    class Meta:
        model = Direccion
        fields = [
            'id',
            'calle',
            'numero',
            'piso_depto',
            'referencia',
            'localidad',
            'partido',
            'provincia',
            'codigo_postal',
            'direccion_formateada',
            'place_id',
            'latitud',
            'longitud',
        ]
        read_only_fields = ['id']
        extra_kwargs = {
            field: {'required': False, 'allow_null': True, 'allow_blank': True} for field in OPTIONAL_ADDRESS_FIELDS
        }
        extra_kwargs['piso_depto']['error_messages'] = {
            'max_length': f'El piso o depto puede tener hasta {FLOOR_MAX_LENGTH} caracteres. Las referencias van en Referencia para la entrega.',
        }
        extra_kwargs['referencia']['error_messages'] = {
            'max_length': f'La referencia puede tener hasta {REFERENCE_MAX_LENGTH} caracteres.',
        }

    def to_internal_value(self, data):
        from_google = isinstance(data, dict) and bool(data.get('place_id'))
        self.address_fields = self.google_address_fields if from_google else self.manual_address_fields
        return super().to_internal_value(data)

    def validate(self, attrs):
        for field in OPTIONAL_ADDRESS_FIELDS:
            if field in attrs and not (attrs[field] or '').strip():
                attrs[field] = None

        if ('latitud' in attrs or 'longitud' in attrs) and (attrs.get('latitud') is None) != (attrs.get('longitud') is None):
            raise serializers.ValidationError('La ubicación tiene que tener latitud y longitud.')

        # En un PATCH, si no llega la dirección formateada, queda la que estaba.
        partial = getattr(self.root, 'partial', False)
        if not partial and not (attrs.get('direccion_formateada') or '').strip():
            attrs['direccion_formateada'] = format_address(attrs)
        return attrs


def format_address(attrs):
    '''
    Arma la dirección en una línea para las escritas a mano.
    Ej.: "Av. Rivadavia 14500, Ramos Mejía, La Matanza, Buenos Aires".
    '''
    street = ' '.join(part for part in (attrs.get('calle'), attrs.get('numero')) if part)
    parts = (street, attrs.get('localidad'), attrs.get('partido'), attrs.get('provincia'))
    return ', '.join(part for part in parts if part)


class ClientCreateSerializer(CapitalizedFieldsMixin, serializers.ModelSerializer):
    '''
    DTO para la creación o modificación de clientes.
    '''
    capitalized_fields = ('razon_social', 'nombre_fantasia')

    cuit = serializers.RegexField(
        regex=r'^\d{11}$',
        error_messages={
            'invalid': 'El CUIT debe contener exactamente 11 números.'
        }
    )

    cuenta_corriente = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        required=False,
        error_messages={
            'invalid': 'Ingresá un número válido.',
            'max_digits': 'El número es demasiado grande.',
            'max_decimal_places': 'Máximo 2 decimales permitidos.',
        }
    )


    direccion = AddressSerializer()
    direccion_entrega = AddressSerializer(required=False, allow_null=True)
    condicion_IVA = serializers.PrimaryKeyRelatedField(queryset=TipoCondicionIva.objects.all())
    lista_precios = serializers.PrimaryKeyRelatedField(queryset=ListaPrecios.objects.all(), required=False, allow_null=True)
    contactos = ContactSerializer(many=True)

    class Meta:
        model = Cliente
        fields = [
            'id',
            'cuit',
            'razon_social',
            'cuenta_corriente',
            'direccion',
            'condicion_IVA',
            'contactos',
            'fecha_inicio_ventas',
            'nombre_fantasia',
            'estado',
            'lista_precios',
            'direccion_entrega',
        ]

    def validate_contactos(self, value):
        return validate_contacts(value)

    def validate_cuit(self, value):
        if Cliente.objects.filter(cuit=value).exists():
            raise serializers.ValidationError('El CUIT ya se encuentra registrado.')
        return value

    def validate_razon_social(self, value):
        if Cliente.objects.filter(razon_social__iexact=value).exists():
            raise serializers.ValidationError('La razón social ya se encuentra registrada.')
        return value

class ClientUpdateSerializer(CapitalizedFieldsMixin, serializers.ModelSerializer):
    '''
    DTO para la creación o modificación de clientes.
    '''
    capitalized_fields = ('razon_social', 'nombre_fantasia')

    cuit = serializers.RegexField(
        regex=r'^\d{11}$',
        error_messages={
            'invalid': 'El CUIT debe contener exactamente 11 números.'
        }
    )

    cuenta_corriente = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        required=False,
        error_messages={
            'invalid': 'Ingresá un número válido.',
            'max_digits': 'El número es demasiado grande.',
            'max_decimal_places': 'Máximo 2 decimales permitidos.',
        }
    )

    direccion = AddressSerializer()
    direccion_entrega = AddressSerializer(required=False, allow_null=True)
    condicion_IVA = serializers.PrimaryKeyRelatedField(queryset=TipoCondicionIva.objects.all())
    lista_precios = serializers.PrimaryKeyRelatedField(queryset=ListaPrecios.objects.all(), required=False, allow_null=True)
    contactos = ContactSerializer(many=True)

    class Meta:
        model = Cliente
        fields = [
            'id',
            'cuit',
            'razon_social',
            'cuenta_corriente',
            'direccion',
            'condicion_IVA',
            'contactos',
            'fecha_inicio_ventas',
            'nombre_fantasia',
            'estado',
            'lista_precios',
            'direccion_entrega',
        ]

    def validate_contactos(self, value):
        return validate_contacts(value)

    def validate_cuit(self, cuit):
        if Cliente.objects.filter(cuit=cuit).exclude(id=self.instance.id).exists():
            raise serializers.ValidationError('El CUIT ya se encuentra registrado.')
        return cuit

    def validate_razon_social(self, razon_social):
        if Cliente.objects.filter(razon_social__iexact=razon_social).exclude(id=self.instance.id).exists():
            raise serializers.ValidationError('La razón social ya se encuentra registrada.')
        return razon_social

class ClientQueryParamsSerializer(serializers.Serializer):
    cuit = serializers.CharField(required=False, max_length=11, allow_blank=True, error_messages={
        'max_length': 'El cuit debe tener 11 números, sin caracteres especiales.',
        'invalid': 'El cuit debe tener 11 números, sin caracteres especiales.'
    })
    searchQuery = serializers.CharField(required=False, allow_blank=True)
    address = serializers.CharField(required=False, allow_blank=True)
    state = serializers.ChoiceField(choices=ClientState.CHOICES, required=False)

class ClientResponseSerializer(serializers.ModelSerializer):
    '''
    DTO para mostrar la información del cliente
    '''
    direccion = AddressSerializer(read_only=True)
    condicion_IVA = ConditionIvaTypeSerializer()
    lista_precios = PricesListSerializer(read_only=True)
    direccion_entrega = AddressSerializer(read_only=True, allow_null=True)
    contactos = ContactSerializer(many=True, read_only=True)

    class Meta:
        model = Cliente
        fields = [
            'id',
            'cuit',
            'razon_social',
            'cuenta_corriente',
            'direccion',
            'condicion_IVA',
            'contactos',
            'fecha_inicio_ventas',
            'nombre_fantasia',
            'estado',
            'lista_precios',
            'direccion_entrega',
        ]