from django.db import models
from simple_history.models import HistoricalRecords
from producto.models import Producto
from factura.models import Factura
from tipo_venta.models import TipoVenta

class FacturaProducto(models.Model):
    id = models.SmallAutoField(primary_key=True)
    producto = models.ForeignKey(Producto, on_delete=models.PROTECT)
    factura = models.ForeignKey(Factura, on_delete=models.CASCADE)
    tipo_venta = models.ForeignKey(TipoVenta, on_delete=models.PROTECT)
    
    cantidad = models.DecimalField(max_digits=10, decimal_places=2)
    precio_aplicado = models.DecimalField(max_digits=10, decimal_places=2)
    iva_rate = models.DecimalField(max_digits=5, decimal_places=2, default=10.5)
    

    history = HistoricalRecords(table_name='factura_producto_historial')

    class Meta:
        db_table = 'factura_producto'
        constraints = [
            models.UniqueConstraint(
                fields=['factura', 'producto'],
                name='unique_producto_por_factura'
            )
        ]