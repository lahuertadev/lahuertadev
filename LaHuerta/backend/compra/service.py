from django.db import transaction
from django.db.models import Sum
from django.utils import timezone
from decimal import Decimal
from .interfaces import IBuyRepository
from .exceptions import (
    BuyCancelBlockedException,
    BuyEditBlockedException,
    BuyNotFoundException,
    BuySupplierChangeBlockedException,
)
from compra_producto.interfaces import IBuyProductRepository
from proveedor.constants import AccountMovementType
from proveedor.service import SupplierAccountService
from pago_compra.constants import PaymentState
from .constants import BuyState, PAYMENT_STATUS_PAID, PAYMENT_STATUS_PARTIAL, PAYMENT_STATUS_PENDING


class BuyService:

    def __init__(
        self,
        buy_repository: IBuyRepository,
        buy_product_repository: IBuyProductRepository,
        account_service: SupplierAccountService,
    ):
        self.buy_repository = buy_repository
        self.buy_product_repository = buy_product_repository
        self.account_service = account_service

    @transaction.atomic
    def create_buy(self, data: dict):
        products = data.pop('items', None) or []
        supplier = data['proveedor']
        sign = Decimal(str(data.get('senia', 0)))

        amount = self._calculate_subtotal(products) if products else Decimal(str(data['importe']))

        buy = self.buy_repository.create(
            proveedor=supplier,
            fecha=data['fecha'],
            importe=amount,
            senia=sign,
        )

        if products:
            self.buy_product_repository.create_products(buy, products)

        self.account_service.record_movement(
            supplier, AccountMovementType.PURCHASE, amount - sign, buy.fecha, compra=buy,
        )

        return buy

    def create_bulk_buys(self, buys: list[tuple[int, dict]]):
        '''
        Crea varias compras de forma independiente: cada una corre en su propia
        transacción (create_buy).
        '''
        created = []
        failed = []

        for index, data in buys:
            try:
                created.append((index, self.create_buy(data)))
            except Exception as e:
                failed.append((index, e))

        return created, failed

    @transaction.atomic
    def update_buy(self, buy_id: int, data: dict):
        compra = self.buy_repository.get_by_id(buy_id)
        if not compra:
            raise BuyNotFoundException('Compra no encontrada.')
        if compra.estado_compra == BuyState.ANULADA:
            raise BuyEditBlockedException('No se puede editar una compra anulada.')

        old_importe = compra.importe
        old_senia   = compra.senia
        old_proveedor = compra.proveedor

        new_proveedor = data.get('proveedor', old_proveedor)
        has_current_payments = compra.pagocompra_set.filter(estado_pago=PaymentState.VIGENTE).exists()
        if new_proveedor.id != old_proveedor.id and has_current_payments:
            raise BuySupplierChangeBlockedException(
                'No se puede cambiar el proveedor: la compra ya tiene pagos registrados. '
                'Anulá esos pagos primero.'
            )
        new_senia = Decimal(str(data['senia'])) if 'senia' in data else old_senia

        if 'fecha' in data:
            compra.fecha = data['fecha']

        products = data.get('items', None)

        # Importe es siempre el total bruto de la factura (sin descontar seña).
        if products:
            new_importe = self._calculate_subtotal(products)
            compra.importe = new_importe
            self.buy_product_repository.replace_products(compra, products)
        elif 'importe' in data:
            # Solo el total: la compra deja de tener detalle de productos.
            new_importe = Decimal(str(data['importe']))
            compra.importe = new_importe
            self.buy_product_repository.replace_products(compra, [])
        else:
            new_importe = old_importe

        compra.senia = new_senia

        # _adjust_supplier_balance trabaja con deudas netas (importe - seña).
        self._adjust_supplier_balance(
            compra, old_proveedor, new_proveedor,
            old_importe - old_senia,
            new_importe - new_senia,
        )

        compra.proveedor = new_proveedor
        self.buy_repository.save(compra)

        return compra

    @transaction.atomic
    def cancel_buy(self, buy_id: int, reason: str):
        '''
        Anula la compra: descuenta su deuda neta (importe menos seña) de la CC del proveedor y la deja como registro, con la fecha y el motivo. Los pagos que la cubren no se tocan: los pagos vigentes pasan a quedar a cuenta.
        '''
        buy = self.buy_repository.get_by_id(buy_id)
        if not buy:
            raise BuyNotFoundException('Compra no encontrada.')
        if buy.estado_compra == BuyState.ANULADA:
            raise BuyCancelBlockedException('La compra ya está anulada.')

        self.account_service.record_movement(
            buy.proveedor, AccountMovementType.PURCHASE_CANCEL, -(buy.importe - buy.senia),
            timezone.localdate(), compra=buy,
        )

        return self.buy_repository.update(buy, {
            'estado_compra': BuyState.ANULADA,
            'fecha_anulacion': timezone.localdate(),
            'motivo_anulacion': reason,
        })

    @staticmethod
    def _calculate_total_paid(buy) -> Decimal:
        '''
        Seña más lo que los pagos vigentes le imputan a la compra. Usa la annotation
        total_payments del repositorio si está; si no, hace la consulta.
        '''
        payments = getattr(buy, 'total_payments', None)
        if payments is None:
            payments = buy.payment_applications.filter(
                pago_compra__estado_pago=PaymentState.VIGENTE,
            ).aggregate(total=Sum('importe'))['total'] or Decimal('0')
        return Decimal(str(payments)) + Decimal(str(buy.senia))

    @staticmethod
    def calculate_payment_status(buy) -> str:
        '''
        Clasifica el estado de pago según cuánto se abonó del importe total.
        '''
        
        total_paid = BuyService._calculate_total_paid(buy)
        amount = Decimal(str(buy.importe))
        if total_paid <= 0:
            return PAYMENT_STATUS_PENDING
        if total_paid >= amount:
            return PAYMENT_STATUS_PAID
        return PAYMENT_STATUS_PARTIAL

    @staticmethod
    def calculate_outstanding_balance(buy) -> Decimal:
        '''
        Calcula el saldo pendiente. Nunca retorna negativo; una compra anulada no tiene saldo.
        '''
        if buy.estado_compra == BuyState.ANULADA:
            return Decimal('0')

        balance = Decimal(str(buy.importe)) - BuyService._calculate_total_paid(buy)
        return max(balance, Decimal('0'))

    def _calculate_subtotal(self, products: list[dict]) -> Decimal:
        '''
        Calcula el subtotal
        '''

        return sum(
            Decimal(str(product['cantidad_producto'])) * Decimal(str(product['precio_bulto']))
            for product in products
        )

    def _adjust_supplier_balance(self, buy, old_proveedor, new_proveedor, old_debt: Decimal, new_debt: Decimal) -> None:
        '''Registra la edición en la CC: la diferencia, o la deuda entera en cada proveedor si cambió.'''
        today = timezone.localdate()
        edit = AccountMovementType.PURCHASE_EDIT

        if old_proveedor != new_proveedor:
            self.account_service.record_movement(old_proveedor, edit, -old_debt, today, compra=buy)
            self.account_service.record_movement(new_proveedor, edit, new_debt, today, compra=buy)
            return

        self.account_service.record_movement(old_proveedor, edit, new_debt - old_debt, today, compra=buy)
