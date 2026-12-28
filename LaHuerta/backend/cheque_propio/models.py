from django.db import models
from simple_history.models import HistoricalRecords
from banco.models import Banco


class OwnCheck(models.Model):

    class State(models.TextChoices):
        EMITIDO = 'EMITIDO', 'Emitido'
        COBRADO = 'COBRADO', 'Cobrado'
        ANULADO = 'ANULADO', 'Anulado'
        RECHAZADO = 'RECHAZADO', 'Rechazado'

    numero = models.IntegerField()
    importe = models.DecimalField(max_digits=10, decimal_places=2)
    fecha_emision = models.DateField()
    fecha_deposito = models.DateField(blank=True, null=True)
    fecha_vencimiento = models.DateField()
    banco = models.ForeignKey(Banco, on_delete=models.PROTECT)
    estado = models.CharField(max_length=20, choices=State.choices, default=State.EMITIDO)
    observaciones = models.CharField(max_length=255, blank=True, null=True)
    # Pago vigente en el que se usó el cheque, igual que cheque.pago_compra (DEV-150). Se vacía al
    # anular el pago; el historial de pagos del cheque queda en pago_compra_cheque_propio.
    pago_compra = models.ForeignKey('pago_compra.PagoCompra', null=True, blank=True, on_delete=models.SET_NULL)

    def __str__(self):
        return f'Cheque Propio N°{self.numero} ({self.banco.descripcion})'

    history = HistoricalRecords(table_name='cheque_propio_historial')

    class Meta:
        db_table = 'cheque_propio'
        constraints = [
            models.UniqueConstraint(fields=['numero', 'banco'], name='unique_own_check_numero_banco'),
        ]
