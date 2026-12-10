from .models import Proveedor, MovimientoCuentaCorrienteProveedor
from .constants import AccountMovementType
from pago_compra.constants import PaymentState
from compra.models import Compra
from pago_compra.models import PagoCompra
from movimiento_vacio.models import MovimientoVacio
from .interfaces import ISupplierRepository, ISupplierAccountRepository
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


class SupplierAccountRepository(ISupplierAccountRepository):
    '''Movimientos de la cuenta corriente de los proveedores.'''

    def lock_balance(self, supplier):
        '''Bloquea al proveedor hasta el fin de la transacción y trae su saldo guardado.'''
        supplier.cuenta_corriente = (
            Proveedor.objects.select_for_update()
            .values_list('cuenta_corriente', flat=True)
            .get(pk=supplier.pk)
        )
        return supplier

    def save_balance(self, supplier):
        supplier.save(update_fields=['cuenta_corriente'])
        return supplier

    def create_movement(self, supplier, movement_type, amount, previous_balance, new_balance, date, **origin):
        '''origin: el registro que lo originó, con el nombre de su campo (compra=..., cheque=..., etc.).'''
        return MovimientoCuentaCorrienteProveedor.objects.create(
            proveedor=supplier,
            tipo=movement_type,
            importe=amount,
            saldo_anterior=previous_balance,
            saldo_posterior=new_balance,
            fecha=date,
            **origin,
        )

    @staticmethod
    def _base_queryset():
        return MovimientoCuentaCorrienteProveedor.objects.select_related('cheque', 'cheque_propio')

    def get_by_buy(self, buy):
        '''Movimientos de la compra, en el orden en que se registraron.'''
        return self._base_queryset().filter(compra=buy).order_by('id')

    def get_by_purchase_payment(self, payment):
        '''
        Movimientos del pago y de sus cheques, en orden. En un pago anulado, solo los de cheques anteriores
        a la anulación: después el cheque puede usarse en otro pago.
        '''
        movements = self._base_queryset()
        own = Q(pago_compra=payment)
        checks = (
            Q(cheque__purchase_payment_uses__pago_compra=payment)
            | Q(cheque_propio__payment_uses__pago_compra=payment)
        )

        if payment.estado_pago == PaymentState.ANULADO:
            cancellation = (
                movements.filter(pago_compra=payment, tipo=AccountMovementType.PAYMENT_CANCEL)
                .order_by('id').first()
            )
            if not cancellation:
                return movements.filter(own).order_by('id')
            checks &= Q(id__lt=cancellation.id)

        return movements.filter(own | checks).distinct().order_by('id')
