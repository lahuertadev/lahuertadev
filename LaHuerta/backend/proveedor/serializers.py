from rest_framework import serializers
from core.mixins import CapitalizedFieldsMixin
from .models import Proveedor, MovimientoCuentaCorrienteProveedor
from mercado.models import Mercado
from mercado.serializers import MarketSerializer
from .exceptions import SupplierNameAlreadyExistsException
from contacto.serializers import ContactSerializer, validate_contacts


class SupplierCreateSerializer(CapitalizedFieldsMixin, serializers.ModelSerializer):
    '''
    DTO para la creación de proveedores.
    '''
    capitalized_fields = ('nombre', 'nombre_fantasia')
    mercado = serializers.PrimaryKeyRelatedField(queryset=Mercado.objects.all())
    nave = serializers.IntegerField(required=False, allow_null=True)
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

    contactos = ContactSerializer(many=True)

    class Meta:
        model = Proveedor
        fields = ['id', 'nombre', 'puesto', 'nave', 'contactos', 'cuenta_corriente', 'nombre_fantasia', 'mercado']

    def validate_contactos(self, value):
        return validate_contacts(value)

    def validate_nombre(self, value):
        if Proveedor.objects.filter(nombre__iexact=value).exists():
            raise SupplierNameAlreadyExistsException('El nombre ya se encuentra registrado.')
        return value


class SupplierUpdateSerializer(CapitalizedFieldsMixin, serializers.ModelSerializer):
    '''
    DTO para la modificación de proveedores.
    '''
    capitalized_fields = ('nombre', 'nombre_fantasia')
    mercado = serializers.PrimaryKeyRelatedField(queryset=Mercado.objects.all())
    nave = serializers.IntegerField(required=False, allow_null=True)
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

    contactos = ContactSerializer(many=True)

    class Meta:
        model = Proveedor
        fields = ['id', 'nombre', 'puesto', 'nave', 'contactos', 'cuenta_corriente', 'nombre_fantasia', 'mercado']

    def validate_contactos(self, value):
        return validate_contacts(value)

    def validate_nombre(self, value):
        instance = self.instance
        if Proveedor.objects.filter(nombre__iexact=value).exclude(id=instance.id).exists():
            raise SupplierNameAlreadyExistsException('El nombre ya se encuentra registrado.')
        return value


class SupplierQueryParamsSerializer(serializers.Serializer):
    searchQuery = serializers.CharField(required=False, allow_blank=True)
    mercado = serializers.CharField(required=False, allow_blank=True)


class SupplierSerializer(serializers.ModelSerializer):
    '''
    DTO de respuesta del proveedor.
    '''
    mercado = MarketSerializer()
    contactos = ContactSerializer(many=True, read_only=True)

    class Meta:
        model = Proveedor
        fields = [
            'id',
            'nombre',
            'puesto',
            'nave',
            'contactos',
            'cuenta_corriente',
            'nombre_fantasia',
            'mercado',
        ]


class SupplierAccountMovementSerializer(serializers.ModelSerializer):
    '''
    Movimiento de la cuenta corriente del proveedor, para los detalles de compras y pagos: el saldo
    antes y después de la operación. numero_cheque: el del cheque rechazado o anulado, si lo hay.
    '''
    descripcion = serializers.CharField(source='get_tipo_display', read_only=True)
    numero_cheque = serializers.SerializerMethodField()

    def get_numero_cheque(self, obj):
        check = obj.cheque or obj.cheque_propio
        return check.numero if check else None

    class Meta:
        model = MovimientoCuentaCorrienteProveedor
        fields = [
            'id', 'fecha', 'tipo', 'descripcion', 'importe', 'saldo_anterior', 'saldo_posterior',
            'numero_cheque',
        ]
