from .models import Proveedor
from compra.models import Compra
from pago_compra.models import PagoCompra
from movimiento_vacio.models import MovimientoVacio
from .interfaces import ISupplierRepository
from django.db.models import Q


class SupplierRepository(ISupplierRepository):

    def get_all_suppliers(self, searchQuery=None, mercado=None):
        queryset = Proveedor.objects.select_related('mercado').prefetch_related('contactos')

        if searchQuery:
            queryset = queryset.filter(
                Q(nombre__icontains=searchQuery) |
                Q(nombre_fantasia__icontains=searchQuery)
            )

        if mercado:
            queryset = queryset.filter(mercado__descripcion__icontains=mercado)

        return queryset

    def get_supplier_by_id(self, id):
        return Proveedor.objects.select_related('mercado').filter(id=id).first()

    def create_supplier(self, data):
        supplier = Proveedor(**data)
        supplier.save()
        return supplier

    def modify_supplier(self, supplier, data):
        for key, value in data.items():
            setattr(supplier, key, value)

        supplier.save()
        return supplier

    def delete_supplier(self, supplier):
        supplier.delete()

    def update_balance(self, supplier):
        supplier.save(update_fields=['cuenta_corriente'])
        return supplier

    def get_related_records(self, supplier):
        '''
        Devuelve qué registros tiene el proveedor que impiden eliminarlo,
        en el orden en que se muestran: compras, pagos y movimientos de vacíos.
        '''
        related_records = []
        if Compra.objects.filter(proveedor=supplier).exists():
            related_records.append('compras')
        if PagoCompra.objects.filter(proveedor=supplier).exists():
            related_records.append('pagos')
        if MovimientoVacio.objects.filter(proveedor=supplier).exists():
            related_records.append('movimientos de vacíos')
        return related_records
