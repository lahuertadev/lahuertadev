from django.db import models
from simple_history.models import HistoricalRecords
from tipo_gasto.models import TipoGasto

class Gasto(models.Model):
    fecha = models.DateField()
    importe = models.DecimalField(max_digits=10, decimal_places=2)
    tipo_gasto = models.ForeignKey(TipoGasto, on_delete=models.CASCADE)

    def __str__(self):
        return f'{self.fecha} - {self.importe}'
    
    history = HistoricalRecords(table_name='gasto_historial')

    class Meta:
        db_table = 'gasto' 