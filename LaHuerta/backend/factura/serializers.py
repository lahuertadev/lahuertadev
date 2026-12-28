from rest_framework import serializers
from .models import Factura
from tipo_factura.models import TipoFactura
from cliente.models import Cliente
from tipo_factura.serializers import BillTypeSerializer
from cliente.serializers import ClientResponseSerializer
from factura_producto.serializers import BillItemResponseSerializer, BillItemCreateSerializer


def validate_unique_products(items):
    seen = set()
    duplicated = set()

    for item in items:
        product = item['producto']
        product_id = product.id

        if product_id in seen:
            duplicated.add(product.descripcion)

        seen.add(product_id)

    if duplicated:
        duplicated_list = ', '.join(sorted(duplicated))
        raise serializers.ValidationError(
            f'No se puede agregar el mismo producto más de una vez en la factura. '
            f'Productos duplicados: {duplicated_list}.'
        )


class AssociatedBillSerializer(serializers.ModelSerializer):
    tipo_factura = BillTypeSerializer()

    class Meta:
        model = Factura
        fields = ['id', 'numero_comprobante', 'fecha', 'subtotal', 'total', 'tipo_factura']


class BillResponseSerializer(serializers.ModelSerializer):
    '''
    DTO de lectura: factura con cliente, tipo, e ítems anidados.
    '''
    cliente = ClientResponseSerializer()
    tipo_factura = BillTypeSerializer()
    items = BillItemResponseSerializer(many=True, source='facturaproducto_set')
    factura_asociada = AssociatedBillSerializer(read_only=True)
    facturado = serializers.BooleanField(read_only=True, default=False)

    class Meta:
        model = Factura
        fields = ['id', 'fecha', 'subtotal', 'total', 'cliente', 'tipo_factura', 'items',
                  'numero_comprobante', 'cae', 'cae_vto', 'factura_asociada', 'facturado']


class BillCreateSerializer(serializers.Serializer):
    '''
    DTO para crear una factura (POST).
    Recibe ids de cliente y tipo_factura, fecha e ítems.
    El importe total se calcula en el repositorio a partir de los ítems.
    factura_asociada: la factura original de una Nota de Débito o Crédito, o el remito
    del que sale una factura.
    '''
    cliente = serializers.PrimaryKeyRelatedField(queryset=Cliente.objects.all())
    tipo_factura = serializers.PrimaryKeyRelatedField(queryset=TipoFactura.objects.all())
    fecha = serializers.DateField()
    items = BillItemCreateSerializer(many=True)
    factura_asociada = serializers.PrimaryKeyRelatedField(
        queryset=Factura.objects.all(), required=False, allow_null=True
    )

    def validate_items(self, items):
        if not items:
            raise serializers.ValidationError('La factura debe tener al menos un producto.')

        validate_unique_products(items)
        return items


class BillUpdateSerializer(serializers.Serializer):
    '''
    DTO para editar una factura (PUT / PATCH).
    Todos los campos son opcionales; si se envían ítems se reemplazan completamente.
    Al editar los ítems se recalcula el importe y se ajusta la cuenta corriente del cliente.
    '''
    tipo_factura = serializers.PrimaryKeyRelatedField(queryset=TipoFactura.objects.all(), required=False)
    cliente = serializers.PrimaryKeyRelatedField(queryset=Cliente.objects.all(), required=False)
    fecha = serializers.DateField(required=False)
    items = BillItemCreateSerializer(many=True, required=False)

    def validate_items(self, items):
        if items is not None and len(items) == 0:
            raise serializers.ValidationError('La factura debe tener al menos un producto.')
        
        validate_unique_products(items)
        return items


class BillQueryParamsSerializer(serializers.Serializer):
    client_id    = serializers.IntegerField(required=False)
    cuit         = serializers.CharField(required=False)
    business_name = serializers.CharField(required=False)
    amount_min   = serializers.DecimalField(max_digits=10, decimal_places=2, required=False)
    amount_max   = serializers.DecimalField(max_digits=10, decimal_places=2, required=False)
    date_from    = serializers.DateField(required=False)
    date_to      = serializers.DateField(required=False)
    bill_type_id = serializers.IntegerField(required=False)
