from datetime import date
from decimal import Decimal
from django.db import transaction
from django.utils import timezone
from estado_cheque.models import EstadoCheque
from estado_cheque import constants as check_status
from pago_cliente.service import apply_rejected_check
from pago_compra.service import reduce_payment_amount
from proveedor.constants import AccountMovementType
from .exceptions import CheckAlreadyEndorsedException, CheckInvalidStateException, CheckInvalidTransitionException


class CheckService:

    def __init__(self, check_repository, client_repository=None, account_service=None, payment_repository=None,
                 client_payment_repository=None):
        self.check_repository = check_repository
        self.client_repository = client_repository
        self.account_service = account_service
        self.payment_repository = payment_repository
        self.client_payment_repository = client_payment_repository

    @transaction.atomic
    def endorse_check(self, check, pago_compra):
        if check.endosado:
            raise CheckAlreadyEndorsedException('El cheque ya fue endosado.')

        if not check.estado or check.estado.descripcion != check_status.EN_CARTERA:
            raise CheckInvalidStateException('Solo se pueden endosar cheques en estado EN_CARTERA.')

        endorsed_state = EstadoCheque.objects.get(descripcion=check_status.ENDOSADO)

        self.check_repository.update(check, {
            'endosado': True,
            'estado': endorsed_state,
            'pago_compra': pago_compra,
            'fecha_endoso': date.today(),
        })

        return check

    @transaction.atomic
    def deposit_check(self, check):
        if not check.estado or check.estado.descripcion != check_status.EN_CARTERA:
            raise CheckInvalidTransitionException('Solo se pueden depositar cheques en estado EN_CARTERA.')

        deposited_state = EstadoCheque.objects.get(descripcion=check_status.DEPOSITADO)
        self.check_repository.update(check, {'estado': deposited_state})
        return check

    @transaction.atomic
    def credit_check(self, check):
        valid_states = (check_status.DEPOSITADO, check_status.ENDOSADO)
        if not check.estado or check.estado.descripcion not in valid_states:
            raise CheckInvalidTransitionException('Solo se pueden acreditar cheques en estado DEPOSITADO o ENDOSADO.')

        credited_state = EstadoCheque.objects.get(descripcion=check_status.ACREDITADO)
        self.check_repository.update(check, {'estado': credited_state})
        return check

    @transaction.atomic
    def reject_check(self, check):
        valid_states = (check_status.DEPOSITADO, check_status.ENDOSADO)
        if not check.estado or check.estado.descripcion not in valid_states:
            raise CheckInvalidTransitionException('Solo se pueden rechazar cheques en estado DEPOSITADO o ENDOSADO.')

        rejected_state = EstadoCheque.objects.get(descripcion=check_status.RECHAZADO)
        self.check_repository.update(check, {'estado': rejected_state})

        if self.client_repository and check.pago_cliente:
            apply_rejected_check(self.client_payment_repository, self.client_repository, check)

        if check.endosado and self.account_service and check.pago_compra:
            amount = Decimal(str(check.importe))
            self.account_service.record_movement(
                check.pago_compra.proveedor, AccountMovementType.CLIENT_CHECK_REJECTED, amount, timezone.localdate(),
                cheque=check,
            )
            reduce_payment_amount(self.payment_repository, check.pago_compra, amount)

        return check
