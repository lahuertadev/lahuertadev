from django.db import models
from simple_history.models import HistoricalRecords
from proveedor.models import Proveedor
from .constants import BuyState, CANCEL_REASON_MAX_LENGTH

class Compra(models.Model):
    fecha = models.DateField(blank=False)
    importe = models.DecimalField(max_digits=10, decimal_places=2)
    senia = models.DecimalField(max_digits=10, decimal_places=2)
    proveedor = models.ForeignKey(Proveedor, on_delete=models.PROTECT)
    estado_compra = models.CharField(max_length=8, choices=BuyState.choices, default=BuyState.VIGENTE)
    fecha_anulacion = models.DateField(null=True, blank=True)
    motivo_anulacion = models.CharField(max_length=CANCEL_REASON_MAX_LENGTH, null=True, blank=True)

    def __str__(self):
        return f'{self.fecha} (Proveedor: {self.proveedor})'

    history = HistoricalRecords(table_name='compra_historial')

    class Meta:
        db_table = 'compra'
