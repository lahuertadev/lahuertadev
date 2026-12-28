from django.db import migrations
from django.utils import timezone

# Motivo de la versión inicial: el service y el repositorio la reconocen por este texto
# (BASELINE_CHANGE_REASON en auditoria/constants.py). Va literal: las migraciones no importan constantes.
BASELINE_REASON = 'Estado al iniciar la auditoría'
BATCH_SIZE = 500

# (app, modelo) de cada tabla auditada.
AUDITED_MODELS = [
    ('cheque', 'Cheque'),
    ('cheque_propio', 'OwnCheck'),
    ('cliente', 'Cliente'),
    ('cliente', 'Direccion'),
    ('compra', 'Compra'),
    ('compra_producto', 'CompraProducto'),
    ('factura', 'Factura'),
    ('factura_producto', 'FacturaProducto'),
    ('gasto', 'Gasto'),
    ('movimiento_vacio', 'MovimientoVacio'),
    ('movimiento_vacio', 'MovimientoVacioContenedor'),
    ('pago_cliente', 'PagoCliente'),
    ('pago_compra', 'ImputacionPago'),
    ('pago_compra', 'PagoCompra'),
    ('pago_compra', 'PagoCompraCheque'),
    ('pago_compra', 'PagoCompraChequePropio'),
    ('pago_factura', 'PagoFactura'),
    ('proveedor', 'MovimientoCuentaCorrienteProveedor'),
    ('proveedor', 'Proveedor'),
]


def create_baseline(apps, schema_editor):
    '''
    Guarda una versión de cada registro que ya existía al empezar la auditoría (DEV-156), sin usuario y con
    el motivo BASELINE_REASON. No se lista como un cambio: sirve de base para comparar el primer cambio
    real del registro y mostrar qué valores cambió. Los registros que ya tienen historial no la necesitan.
    '''
    now = timezone.now()
    for app_label, model_name in AUDITED_MODELS:
        model = apps.get_model(app_label, model_name)
        historical = apps.get_model(app_label, f'Historical{model_name}')
        pk_field = model._meta.pk.attname
        copied = [
            field.attname for field in historical._meta.concrete_fields
            if not field.name.startswith('history_')
        ]
        with_history = set(historical.objects.values_list(pk_field, flat=True).distinct())

        batch = []
        for record in model.objects.exclude(**{f'{pk_field}__in': with_history}).iterator():
            batch.append(historical(
                **{attname: getattr(record, attname) for attname in copied},
                history_date=now,
                history_type='+',
                history_change_reason=BASELINE_REASON,
                history_user_id=None,
            ))
            if len(batch) >= BATCH_SIZE:
                historical.objects.bulk_create(batch)
                batch = []
        if batch:
            historical.objects.bulk_create(batch)


def delete_baseline(apps, schema_editor):
    for app_label, model_name in AUDITED_MODELS:
        historical = apps.get_model(app_label, f'Historical{model_name}')
        historical.objects.filter(history_change_reason=BASELINE_REASON).delete()


class Migration(migrations.Migration):
    dependencies = [
        ('cheque', '0004_historicalcheque'),
        ('cheque_propio', '0009_historicalowncheck'),
        ('cliente', '0013_historicalcliente_historicaldireccion'),
        ('compra', '0006_historicalcompra'),
        ('compra_producto', '0003_historicalcompraproducto'),
        ('factura', '0006_historicalfactura'),
        ('factura_producto', '0005_historicalfacturaproducto'),
        ('gasto', '0002_historicalgasto'),
        ('movimiento_vacio', '0003_historicalmovimientovacio_and_more'),
        ('pago_cliente', '0005_historicalpagocliente'),
        ('pago_compra', '0012_historicalimputacionpago_historicalpagocompra_and_more'),
        ('pago_factura', '0002_historicalpagofactura'),
        ('proveedor', '0008_historicalmovimientocuentacorrienteproveedor_and_more'),
    ]
    operations = [migrations.RunPython(create_baseline, delete_baseline)]
