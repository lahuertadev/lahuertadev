from decimal import Decimal
from django.db import transaction
from django.utils import timezone
from contacto.constants import SUPPLIER_OWNER
from .constants import AccountMovementType
from .exceptions import SupplierHasRelatedRecordsException
from .interfaces import ISupplierAccountRepository, ISupplierRepository


class SupplierAccountService:

    def __init__(self, account_repository: ISupplierAccountRepository):
        self.account_repository = account_repository

    @transaction.atomic
    def record_movement(self, supplier, movement_type, amount, date, **origin):
        '''
        Suma amount (con signo) a la cuenta corriente y registra el movimiento con el saldo antes y después.
        Un importe en cero no registra nada. origin: el registro que lo originó (compra=..., cheque=..., etc.).
        '''
        amount = Decimal(str(amount))
        if not amount:
            return None

        self.account_repository.lock_balance(supplier)
        previous_balance = Decimal(str(supplier.cuenta_corriente))
        new_balance = previous_balance + amount

        supplier.cuenta_corriente = new_balance
        self.account_repository.save_balance(supplier)

        return self.account_repository.create_movement(
            supplier, movement_type, amount, previous_balance, new_balance, date, **origin,
        )


class SupplierService:
    '''Alta, edición y eliminación de proveedores.'''

    def __init__(self, supplier_repository: ISupplierRepository, contact_service, account_service: SupplierAccountService):
        self.supplier_repository = supplier_repository
        self.contact_service = contact_service
        self.account_service = account_service

    @transaction.atomic
    def create_supplier(self, data: dict):
        '''Crea el proveedor con sus contactos. El saldo indicado queda como movimiento de saldo inicial.'''
        data = dict(data)
        contacts = data.pop('contactos')
        initial_balance = data.pop('cuenta_corriente', Decimal('0'))

        supplier = self.supplier_repository.create_supplier(data)
        self.contact_service.sync_contacts(SUPPLIER_OWNER, supplier, contacts)
        self.account_service.record_movement(
            supplier, AccountMovementType.INITIAL_BALANCE, initial_balance, timezone.localdate(),
        )
        return supplier

    @transaction.atomic
    def update_supplier(self, supplier, data: dict):
        '''Guarda el proveedor y sus contactos. Un cambio de saldo queda como ajuste manual por la diferencia.'''
        data = dict(data)
        contacts = data.pop('contactos', None)
        new_balance = data.pop('cuenta_corriente', None)

        updated = self.supplier_repository.modify_supplier(supplier, data)
        if contacts is not None:
            self.contact_service.sync_contacts(SUPPLIER_OWNER, updated, contacts)
        if new_balance is not None:
            self.account_service.record_movement(
                updated, AccountMovementType.MANUAL_ADJUSTMENT,
                Decimal(str(new_balance)) - Decimal(str(updated.cuenta_corriente)), timezone.localdate(),
            )
        return updated

    def delete_supplier(self, supplier):
        '''Elimina el proveedor, salvo que tenga compras, pagos o movimientos de vacíos.'''
        related_records = self.supplier_repository.get_related_records(supplier)
        if related_records:
            raise SupplierHasRelatedRecordsException(
                f'No se puede eliminar el proveedor {supplier.nombre} porque tiene '
                f'{self._join_records(related_records)}: eliminarlo borraría ese historial.'
            )
        self.supplier_repository.delete_supplier(supplier)

    @staticmethod
    def _join_records(records):
        '''Une los registros como en una frase: "compras, pagos y movimientos de vacíos".'''
        if len(records) == 1:
            return records[0]
        return f"{', '.join(records[:-1])} y {records[-1]}"
