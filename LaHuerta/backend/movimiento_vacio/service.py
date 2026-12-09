from django.db import transaction
from django.utils import timezone
from decimal import Decimal
from .interfaces import IEmptyMovementRepository
from .exceptions import EmptyMovementNotFoundException
from .constants import EmptyMovementType
from proveedor.constants import AccountMovementType
from proveedor.service import SupplierAccountService


class EmptyMovementService:

    def __init__(
        self,
        empty_movement_repository: IEmptyMovementRepository,
        account_service: SupplierAccountService,
    ):
        self.empty_movement_repository = empty_movement_repository
        self.account_service = account_service

    @transaction.atomic
    def create_movement(self, data: dict):
        containers = data.pop('contenedores')
        supplier = data['proveedor']
        amount = self._calculate_amount(containers)

        movement = self.empty_movement_repository.create(
            supplier=supplier,
            date=data['fecha'],
            movement_type=data['tipo'],
            receipt_number=data.get('nro_comprobante'),
            amount=amount,
        )

        self.empty_movement_repository.create_containers(movement, containers)

        movement_type = (
            AccountMovementType.EMPTIES_RETURN if movement.tipo == EmptyMovementType.RETURN
            else AccountMovementType.EMPTIES_LOAD
        )
        self.account_service.record_movement(
            supplier, movement_type, self._balance_effect(movement.tipo, amount), movement.fecha,
            movimiento_vacio=movement,
        )

        return movement

    @transaction.atomic
    def update_movement(self, movement_id: int, data: dict):
        movement = self.empty_movement_repository.get_by_id(movement_id)
        if not movement:
            raise EmptyMovementNotFoundException('Movimiento de vacíos no encontrado.')

        old_supplier = movement.proveedor
        old_effect = self._balance_effect(movement.tipo, movement.importe)

        new_supplier = data.get('proveedor', old_supplier)

        if 'fecha' in data:
            movement.fecha = data['fecha']
        if 'tipo' in data:
            movement.tipo = data['tipo']
        if 'nro_comprobante' in data:
            movement.nro_comprobante = data['nro_comprobante']

        containers = data.get('contenedores', None)
        if containers is not None:
            movement.importe = self._calculate_amount(containers)
            self.empty_movement_repository.replace_containers(movement, containers)

        new_effect = self._balance_effect(movement.tipo, movement.importe)

        self._adjust_supplier_balance(movement, old_supplier, new_supplier, old_effect, new_effect)

        movement.proveedor = new_supplier
        self.empty_movement_repository.save(movement)

        return movement

    @transaction.atomic
    def delete_movement(self, movement_id: int):
        movement = self.empty_movement_repository.get_by_id(movement_id)
        if not movement:
            raise EmptyMovementNotFoundException('Movimiento de vacíos no encontrado.')

        # Revierte el efecto en la CC; los movimientos del vale quedan sin origen.
        self.account_service.record_movement(
            movement.proveedor, AccountMovementType.EMPTIES_DELETE,
            -self._balance_effect(movement.tipo, movement.importe), timezone.localdate(),
            movimiento_vacio=movement,
        )

        # Eliminación de renglones automática por CASCADE
        self.empty_movement_repository.delete(movement)

    @staticmethod
    def _calculate_amount(containers: list[dict]) -> Decimal:
        '''
        Calcula el importe del movimiento: Σ(cantidad × precio_unitario).
        '''
        return sum(
            (Decimal(str(container['cantidad'])) * Decimal(str(container['precio_unitario']))
             for container in containers),
            Decimal('0'),
        )

    @staticmethod
    def _balance_effect(movement_type: str, amount: Decimal) -> Decimal:
        '''
        Efecto sobre la CC del proveedor: la carga suma deuda, la devolución la descuenta.
        '''
        amount = Decimal(str(amount))
        return -amount if movement_type == EmptyMovementType.RETURN else amount

    def _adjust_supplier_balance(self, movement, old_supplier, new_supplier, old_effect: Decimal, new_effect: Decimal) -> None:
        '''Registra la edición en la CC: la diferencia, o el efecto entero en cada proveedor si cambió.'''
        today = timezone.localdate()
        edit = AccountMovementType.EMPTIES_EDIT

        if old_supplier != new_supplier:
            self.account_service.record_movement(old_supplier, edit, -old_effect, today, movimiento_vacio=movement)
            self.account_service.record_movement(new_supplier, edit, new_effect, today, movimiento_vacio=movement)
            return

        self.account_service.record_movement(
            old_supplier, edit, new_effect - old_effect, today, movimiento_vacio=movement,
        )
