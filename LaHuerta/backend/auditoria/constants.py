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

# Motivo de la versión inicial que guarda la migración 0001_estado_inicial de cada registro que ya
# existía al empezar la auditoría. No es un cambio: no se lista, pero es la base para comparar el
# primer cambio real del registro.
BASELINE_CHANGE_REASON = 'Estado al iniciar la auditoría'

# Texto de valores que se guardan como código, por modelo y campo: el mismo que muestran sus pantallas.
# Un valor que no está acá se muestra tal cual.
VALUE_LABELS = {
    'cheque.Cheque': {
        'estado': {
            'EN_CARTERA': 'En cartera',
            'DEPOSITADO': 'Depositado',
            'ACREDITADO': 'Acreditado',
            'ENDOSADO': 'Endosado',
            'RECHAZADO': 'Rechazado',
            'ANULADO': 'Anulado',
        },
    },
}


# Tipo de cambio que el listado general distingue dentro de las modificaciones: la que deja el
# registro anulado (el campo de estado pasa al valor de anulado).
CHANGE_TYPE_CANCELLED = ('cancelled', 'Anulación')

# Tipos de cambio por los que se puede filtrar el listado general.
FILTER_CHANGE_TYPES = ('created', 'updated', 'cancelled', 'deleted')

# Tope de cambios del listado general (el proyecto no pagina): los más nuevos que cumplen los filtros.
AUDIT_LIST_LIMIT = 500


# Entidades cuya auditoría se consulta por la API (DEV-156). La clave es la de la URL de la entidad
# (/api/audit/<clave>/<id>/), la misma que usa su propio endpoint.
# label: la sección del sistema, como se ve en el listado general.
# record_label: cómo se nombra un registro en el listado general. Se arma con los campos de la propia
# versión del historial (sin consultar relaciones), así que también sirve para un registro borrado.
# record_label_builder: en lugar de record_label, el nombre lo arma el service (ej. 'bill': el tipo y el
# número del comprobante, que dependen del tipo de factura).
# cancel_field y cancel_value: si la entidad se anula, el campo de estado y el valor de anulado. Se
# compara con el texto del valor, así que también sirve para un estado que es FK (cheque.estado).
# cancel_lookup: el camino para filtrar por ese valor en la base, si no es el mismo campo (una FK).
# Las tablas de detalle (imputaciones, productos de compras y facturas, contenedores de vacíos,
# cheques de pagos, direcciones y movimientos de cuenta corriente) también guardan historial, pero
# todavía no tienen pantalla de auditoría propia.
AUDITED_ENTITIES = {
    'client-payment': {
        'model': 'pago_cliente.PagoCliente',
        'label': 'Pagos de clientes',
        'record_label': 'Pago N.º {id} del {fecha_pago:%d/%m/%Y}',
        'cancel_field': 'estado_pago',
        'cancel_value': ClientPaymentState.ANULADO,
    },
    'purchase-payment': {
        'model': 'pago_compra.PagoCompra',
        'label': 'Pagos de compras',
        'record_label': 'Pago N.º {id} del {fecha_pago:%d/%m/%Y}',
        'cancel_field': 'estado_pago',
        'cancel_value': PurchasePaymentState.ANULADO,
    },
    'checks': {
        'model': 'cheque.Cheque',
        'label': 'Cheques',
        'record_label': 'Cheque N.º {numero}',
        'cancel_field': 'estado',
        'cancel_lookup': 'estado__descripcion',
        'cancel_value': CHECK_STATE_CANCELLED,
    },
    'own-checks': {
        'model': 'cheque_propio.OwnCheck',
        'label': 'Cheques propios',
        'record_label': 'Cheque propio N.º {numero}',
        'cancel_field': 'estado',
        'cancel_value': 'ANULADO',
    },
    'bill': {
        'model': 'factura.Factura',
        'label': 'Facturas',
        'record_label_builder': 'bill',
    },
    'buy': {
        'model': 'compra.Compra',
        'label': 'Compras',
        'record_label': 'Compra N.º {id} del {fecha:%d/%m/%Y}',
        'cancel_field': 'estado_compra',
        'cancel_value': BuyState.ANULADA,
    },
    'expense': {
        'model': 'gasto.Gasto',
        'label': 'Gastos',
        'record_label': 'Gasto N.º {id} del {fecha:%d/%m/%Y}',
    },
    'empty-movement': {
        'model': 'movimiento_vacio.MovimientoVacio',
        'label': 'Movimientos de vacíos',
        'record_label': 'Movimiento N.º {id} del {fecha:%d/%m/%Y}',
    },
    'client': {
        'model': 'cliente.Cliente',
        'label': 'Clientes',
        'record_label': '{razon_social}',
    },
    'supplier': {
        'model': 'proveedor.Proveedor',
        'label': 'Proveedores',
        'record_label': '{nombre}',
    },
}
