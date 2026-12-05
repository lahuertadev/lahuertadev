from django.db import models

# Estados de pago de una compra (se calculan, no se guardan: ver BuyService.calculate_payment_status).
PAYMENT_STATUS_PENDING = 'PENDIENTE'
PAYMENT_STATUS_PARTIAL = 'PARCIAL'
PAYMENT_STATUS_PAID = 'ABONADO'

# Solapas del listado (parámetro payment_status). Sin solapa, o con por pagar o abonadas, el listado
# trae las compras vigentes: por pagar son las pendientes y las parciales (tienen saldo). Anuladas
# trae solo las anuladas.
LIST_STATUS_UNPAID = 'por_pagar'
LIST_STATUS_PAID = 'abonadas'
LIST_STATUS_CANCELLED = 'anuladas'
LIST_STATUS_CHOICES = [LIST_STATUS_UNPAID, LIST_STATUS_PAID, LIST_STATUS_CANCELLED]

# Largo máximo del motivo de anulación (mismo que el de los pagos de clientes).
CANCEL_REASON_MAX_LENGTH = 200


class BuyState(models.TextChoices):
    '''
    Estado de una compra (DEV-159). Una compra no se elimina: se anula y queda como registro.
    Al anularla se descuenta su deuda de la cuenta corriente del proveedor, y lo que le aplicaban
    los pagos vigentes pasa a quedar a cuenta (las imputaciones se conservan como registro).
    '''
    VIGENTE = 'VIGENTE', 'Vigente'
    ANULADA = 'ANULADA', 'Anulada'
