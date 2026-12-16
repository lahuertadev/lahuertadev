from compra.constants import BuyState
from estado_cheque.constants import ANULADO as CHECK_STATE_CANCELLED
from pago_cliente.constants import PaymentState as ClientPaymentState
from pago_compra.constants import PaymentState as PurchasePaymentState


# Tipos de cambio que guarda django-simple-history en history_type.
HISTORY_TYPE_CREATED = '+'
HISTORY_TYPE_UPDATED = '~'
HISTORY_TYPE_DELETED = '-'

# Cómo se expone cada tipo de cambio en la API.
CHANGE_TYPES = {
    HISTORY_TYPE_CREATED: ('created', 'Alta'),
    HISTORY_TYPE_UPDATED: ('updated', 'Modificación'),
    HISTORY_TYPE_DELETED: ('deleted', 'Baja'),
}

BOOLEAN_LABELS = {True: 'Sí', False: 'No'}


# Entidades cuya auditoría se consulta por la API (DEV-156). La clave es la de la URL de la entidad
# (/api/audit/<clave>/<id>/), la misma que usa su propio endpoint.
# cancel_field y cancel_value: si la entidad se anula, el campo de estado y el valor de anulado. Se
# compara con el texto del valor, así que también sirve para un estado que es FK (cheque.estado).
# Las tablas de detalle (imputaciones, productos de compras y facturas, contenedores de vacíos,
# cheques de pagos, direcciones y movimientos de cuenta corriente) también guardan historial, pero
# todavía no tienen pantalla de auditoría propia.
AUDITED_ENTITIES = {
    'client-payment': {
        'model': 'pago_cliente.PagoCliente',
        'cancel_field': 'estado_pago',
        'cancel_value': ClientPaymentState.ANULADO,
    },
    'purchase-payment': {
        'model': 'pago_compra.PagoCompra',
        'cancel_field': 'estado_pago',
        'cancel_value': PurchasePaymentState.ANULADO,
    },
    'checks': {
        'model': 'cheque.Cheque',
        'cancel_field': 'estado',
        'cancel_value': CHECK_STATE_CANCELLED,
    },
    'own-checks': {
        'model': 'cheque_propio.OwnCheck',
        'cancel_field': 'estado',
        'cancel_value': 'ANULADO',
    },
    'bill': {'model': 'factura.Factura'},
    'buy': {
        'model': 'compra.Compra',
        'cancel_field': 'estado_compra',
        'cancel_value': BuyState.ANULADA,
    },
    'expense': {'model': 'gasto.Gasto'},
    'empty-movement': {'model': 'movimiento_vacio.MovimientoVacio'},
    'client': {'model': 'cliente.Cliente'},
    'supplier': {'model': 'proveedor.Proveedor'},
}
