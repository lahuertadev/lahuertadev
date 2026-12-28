from django.db import models
from simple_history.models import HistoricalRecords
from tipo_condicion_iva.models import TipoCondicionIva
from lista_precios.models import ListaPrecios
from .constants import (
    STREET_MAX_LENGTH,
    STREET_NUMBER_MAX_LENGTH,
    FLOOR_MAX_LENGTH,
    REFERENCE_MAX_LENGTH,
    PLACE_NAME_MAX_LENGTH,
    POSTAL_CODE_MAX_LENGTH,
    FORMATTED_ADDRESS_MAX_LENGTH,
    PLACE_ID_MAX_LENGTH,
    COORDINATE_MAX_DIGITS,
    COORDINATE_DECIMAL_PLACES,
)


class Direccion(models.Model):
    '''
    Dirección de facturación o de entrega de un cliente.
    Si viene de Google tiene place_id y coordenadas; si se escribió a mano o se migró, no.
    '''
    calle = models.CharField(max_length=STREET_MAX_LENGTH, blank=True)
    numero = models.CharField(max_length=STREET_NUMBER_MAX_LENGTH, null=True, blank=True)
    piso_depto = models.CharField(max_length=FLOOR_MAX_LENGTH, null=True, blank=True)
    # Para quien entrega ("portón verde"): no sale en la factura ni en el remito.
    referencia = models.CharField(max_length=REFERENCE_MAX_LENGTH, null=True, blank=True)
    localidad = models.CharField(max_length=PLACE_NAME_MAX_LENGTH)
    partido = models.CharField(max_length=PLACE_NAME_MAX_LENGTH, null=True, blank=True)
    provincia = models.CharField(max_length=PLACE_NAME_MAX_LENGTH)
    codigo_postal = models.CharField(max_length=POSTAL_CODE_MAX_LENGTH, null=True, blank=True)
    direccion_formateada = models.CharField(max_length=FORMATTED_ADDRESS_MAX_LENGTH)
    place_id = models.CharField(max_length=PLACE_ID_MAX_LENGTH, null=True, blank=True)
    latitud = models.DecimalField(
        max_digits=COORDINATE_MAX_DIGITS, decimal_places=COORDINATE_DECIMAL_PLACES, null=True, blank=True,
    )
    longitud = models.DecimalField(
        max_digits=COORDINATE_MAX_DIGITS, decimal_places=COORDINATE_DECIMAL_PLACES, null=True, blank=True,
    )

    def __str__(self):
        return self.direccion_formateada

    history = HistoricalRecords(table_name='direccion_historial')

    class Meta:
        db_table = 'direccion'


class Cliente(models.Model):
    id = models.SmallAutoField(primary_key=True)
    cuit = models.CharField(max_length=11, unique=True)
    razon_social = models.CharField(max_length=70, unique=True)
    cuenta_corriente = models.DecimalField(max_digits=10, decimal_places=2)
    condicion_IVA = models.ForeignKey(TipoCondicionIva, on_delete=models.CASCADE)
    fecha_inicio_ventas = models.DateField(blank=True, null=True)
    nombre_fantasia = models.CharField(max_length=100, blank=True, null=True)
    estado = models.BooleanField(default=True)
    lista_precios = models.ForeignKey(ListaPrecios, on_delete=models.SET_NULL, null=True, blank=True)
    # Cada dirección es de un solo cliente y se borra con él.
    direccion = models.OneToOneField(Direccion, on_delete=models.PROTECT, related_name='+')
    direccion_entrega = models.OneToOneField(
        Direccion, on_delete=models.SET_NULL, null=True, blank=True, related_name='+',
    )

    history = HistoricalRecords(table_name='cliente_historial')

    class Meta:
        db_table = 'cliente'
