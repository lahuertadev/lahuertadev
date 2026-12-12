from django.db import models


class AccountMovementType(models.TextChoices):
    '''
    Tipos de movimiento de la cuenta corriente de un proveedor. Cada uno registra cuánto
    subió o bajó la cuenta y con qué saldo quedó.
    '''
    INITIAL_BALANCE = 'SALDO_INICIAL', 'Saldo inicial'
    MANUAL_ADJUSTMENT = 'AJUSTE_MANUAL', 'Ajuste manual'
    PURCHASE = 'COMPRA', 'Compra'
    PURCHASE_EDIT = 'EDICION_COMPRA', 'Edición de compra'
    PURCHASE_CANCEL = 'ANULACION_COMPRA', 'Anulación de compra'
    PAYMENT = 'PAGO', 'Pago'
    PAYMENT_EDIT = 'EDICION_PAGO', 'Edición de pago'
    PAYMENT_CANCEL = 'ANULACION_PAGO', 'Anulación de pago'
    EMPTIES_LOAD = 'CARGA_VACIOS', 'Carga de vacíos'
    EMPTIES_RETURN = 'DEVOLUCION_VACIOS', 'Devolución de vacíos'
    EMPTIES_EDIT = 'EDICION_VACIOS', 'Edición de vale de vacíos'
    EMPTIES_DELETE = 'ELIMINACION_VACIOS', 'Eliminación de vale de vacíos'
    CLIENT_CHECK_REJECTED = 'CHEQUE_CLIENTE_RECHAZADO', 'Cheque de cliente rechazado'
    OWN_CHECK_REJECTED = 'CHEQUE_PROPIO_RECHAZADO', 'Cheque propio rechazado'
    OWN_CHECK_CANCELLED = 'CHEQUE_PROPIO_ANULADO', 'Cheque propio anulado'

ORIGIN_FIELDS = ('compra', 'pago_compra', 'movimiento_vacio', 'cheque', 'cheque_propio')
