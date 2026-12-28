from itertools import combinations

from django.db import models
from simple_history.models import HistoricalRecords
from django.db.models import F, Q
from mercado.models import Mercado
from .constants import AccountMovementType, ORIGIN_FIELDS

class Proveedor(models.Model):
    nombre = models.CharField(max_length=20, unique=True, blank=False)
    puesto = models.SmallIntegerField(blank=False)
    nave = models.SmallIntegerField(null=True, blank=True)
    cuenta_corriente = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    nombre_fantasia = models.CharField(max_length=50)
    mercado = models.ForeignKey(Mercado, on_delete=models.PROTECT)

    def __str__(self):
        return f'{self.nombre} (Puesto: {self.puesto} - Nave:{self.nave})'

    history = HistoricalRecords(table_name='proveedor_historial')

    class Meta:
        db_table = 'proveedor'


class MovimientoCuentaCorrienteProveedor(models.Model):
    '''
    Movimiento de la cuenta corriente de un proveedor: cada operación que la sube o la baja, con el saldo antes y después.
    '''
    proveedor = models.ForeignKey(Proveedor, on_delete=models.CASCADE, related_name='account_movements')
    fecha = models.DateField()
    fecha_hora_carga = models.DateTimeField(auto_now_add=True)
    tipo = models.CharField(max_length=30, choices=AccountMovementType.choices)
    importe = models.DecimalField(max_digits=10, decimal_places=2)
    saldo_anterior = models.DecimalField(max_digits=10, decimal_places=2)
    saldo_posterior = models.DecimalField(max_digits=10, decimal_places=2)
    compra = models.ForeignKey(
        'compra.Compra', null=True, blank=True, on_delete=models.PROTECT, related_name='account_movements',
    )
    pago_compra = models.ForeignKey(
        'pago_compra.PagoCompra', null=True, blank=True, on_delete=models.PROTECT, related_name='account_movements',
    )
    movimiento_vacio = models.ForeignKey(
        'movimiento_vacio.MovimientoVacio', null=True, blank=True, on_delete=models.SET_NULL,
        related_name='account_movements',
    )
    cheque = models.ForeignKey(
        'cheque.Cheque', null=True, blank=True, on_delete=models.PROTECT, related_name='account_movements',
    )
    cheque_propio = models.ForeignKey(
        'cheque_propio.OwnCheck', null=True, blank=True, on_delete=models.PROTECT, related_name='account_movements',
    )

    def __str__(self):
        return f'{self.tipo} {self.importe} (Proveedor: {self.proveedor_id})'

    history = HistoricalRecords(table_name='movimiento_cuenta_corriente_proveedor_historial')

    class Meta:
        db_table = 'movimiento_cuenta_corriente_proveedor'
        constraints = [
            models.CheckConstraint(
                check=Q(saldo_posterior=F('saldo_anterior') + F('importe')),
                name='supplier_movement_balance_matches_amount',
            ),
            models.CheckConstraint(
                check=Q(*(
                    Q(**{f'{first}__isnull': True}) | Q(**{f'{second}__isnull': True})
                    for first, second in combinations(ORIGIN_FIELDS, 2)
                )),
                name='supplier_movement_single_origin',
            ),
        ]
