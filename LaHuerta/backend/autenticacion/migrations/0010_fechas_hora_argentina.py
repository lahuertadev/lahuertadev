from django.db import migrations

# DEV-140: desde esta migración la base guarda los datetimes en hora argentina
# (DATABASES['default']['TIME_ZONE'] en settings.py) en vez de UTC. Los registros
# que ya estaban se pasan de UTC a hora argentina restándoles 3 horas.
#
# Argentina no tiene horario de verano desde 2009: el corrimiento es fijo.
# django_migrations no se toca: Django la escribe durante este mismo migrate, ya
# con la zona nueva, y restarle 3 horas correría las migraciones recién aplicadas.
SHIFT_HOURS = 3

DATETIME_COLUMNS = {
    'autenticacion_usuario': ['date_joined', 'last_login', 'approved_at', 'email_verification_code_expires'],
    'django_session': ['expire_date'],
    'django_admin_log': ['action_time'],
    'lista_precios': ['fecha_creacion', 'fecha_actualizacion'],
    'novedad_usuario': ['vista_en'],
    'tutorial_usuario': ['fecha'],
    'movimiento_cuenta_corriente_proveedor': ['fecha_hora_carga'],
    'movimiento_cuenta_corriente_proveedor_historial': ['fecha_hora_carga', 'history_date'],
    'cheque_historial': ['history_date'],
    'cheque_propio_historial': ['history_date'],
    'cliente_historial': ['history_date'],
    'direccion_historial': ['history_date'],
    'compra_historial': ['history_date'],
    'compra_producto_historial': ['history_date'],
    'factura_historial': ['history_date'],
    'factura_producto_historial': ['history_date'],
    'gasto_historial': ['history_date'],
    'imputacion_pago_historial': ['history_date'],
    'movimiento_vacio_historial': ['history_date'],
    'movimiento_vacio_contenedor_historial': ['history_date'],
    'pago_cliente_historial': ['history_date'],
    'pago_compra_historial': ['history_date'],
    'pago_compra_cheque_historial': ['history_date'],
    'pago_compra_cheque_propio_historial': ['history_date'],
    'pago_factura_historial': ['history_date'],
    'proveedor_historial': ['history_date'],
}


def shift_datetimes(connection, hours):
    '''
    Suma `hours` horas (negativo resta) a todas las columnas de DATETIME_COLUMNS.
    '''
    quote = connection.ops.quote_name
    sign = '+' if hours >= 0 else '-'
    with connection.cursor() as cursor:
        for table, columns in DATETIME_COLUMNS.items():
            assignments = ', '.join(
                f'{quote(column)} = {quote(column)} {sign} INTERVAL {abs(hours)} HOUR' for column in columns
            )
            cursor.execute(f'UPDATE {quote(table)} SET {assignments}')


def utc_to_argentina(apps, schema_editor):
    shift_datetimes(schema_editor.connection, -SHIFT_HOURS)


def argentina_to_utc(apps, schema_editor):
    shift_datetimes(schema_editor.connection, SHIFT_HOURS)


class Migration(migrations.Migration):

    dependencies = [
        ('autenticacion', '0009_domicilio_conectores_dpto'),
        ('admin', '0003_logentry_add_action_flag_choices'),
        ('sessions', '0001_initial'),
        ('lista_precios', '0001_initial'),
        ('novedad', '0027_novedad_videos'),
        ('tutorial', '0023_tutorial_videos'),
        ('proveedor', '0008_historicalmovimientocuentacorrienteproveedor_and_more'),
        ('cheque', '0004_historicalcheque'),
        ('cheque_propio', '0009_historicalowncheck'),
        ('cliente', '0013_historicalcliente_historicaldireccion'),
        ('compra', '0006_historicalcompra'),
        ('compra_producto', '0003_historicalcompraproducto'),
        ('factura', '0007_factura_comprobantes_asociados'),
        ('factura_producto', '0005_historicalfacturaproducto'),
        ('gasto', '0002_historicalgasto'),
        ('movimiento_vacio', '0003_historicalmovimientovacio_and_more'),
        ('pago_cliente', '0005_historicalpagocliente'),
        ('pago_compra', '0012_historicalimputacionpago_historicalpagocompra_and_more'),
        ('pago_factura', '0002_historicalpagofactura'),
    ]

    operations = [
        migrations.RunPython(utc_to_argentina, argentina_to_utc),
    ]
