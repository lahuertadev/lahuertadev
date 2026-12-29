import importlib

import pytest
from django.apps import apps as django_apps

from core.tests.factories import (
    make_bank,
    make_category,
    make_container_type,
    make_expense_type,
    make_market,
    make_product,
    make_unit_type,
    make_vat_condition,
)

# Migraciones de datos de DEV-145: cada una normaliza la descripción ya cargada de un catálogo.
CATALOG_MIGRATIONS = [
    ('banco.migrations.0002_capitalizar_datos_existentes', make_bank, 'BANCO galicia', 'Banco Galicia'),
    ('categoria.migrations.0004_capitalizar_datos_existentes', make_category, 'frutas', 'Frutas'),
    ('mercado.migrations.0004_capitalizar_datos_existentes', make_market, 'LINIERS', 'Liniers'),
    ('producto.migrations.0003_capitalizar_datos_existentes', make_product, 'tomate  PERITA', 'Tomate Perita'),
    ('tipo_condicion_iva.migrations.0007_capitalizar_datos_existentes', make_vat_condition, 'resp. inscripto', 'Resp. Inscripto'),
    ('tipo_contenedor.migrations.0006_capitalizar_datos_existentes', make_container_type, 'BOLSA', 'Bolsa'),
    ('tipo_gasto.migrations.0004_capitalizar_datos_existentes', make_expense_type, 'COMBUSTIBLE', 'Combustible'),
    ('tipo_unidad.migrations.0007_capitalizar_datos_existentes', make_unit_type, 'kilogramo', 'Kilogramo'),
]


def _run(migration_path):
    importlib.import_module(migration_path).capitalize_existing(django_apps, None)


@pytest.mark.django_db
@pytest.mark.parametrize('migration_path, make_record, written, expected', CATALOG_MIGRATIONS)
def test_migration_capitalizes_existing_descriptions(migration_path, make_record, written, expected):
    record = make_record(descripcion=written)

    _run(migration_path)

    record.refresh_from_db()
    assert record.descripcion == expected


@pytest.mark.django_db
@pytest.mark.parametrize('migration_path, make_record, written, expected', CATALOG_MIGRATIONS)
def test_migration_skips_records_that_would_clash(migration_path, make_record, written, expected):
    # Solo difieren en los espacios: al normalizarse quedarían iguales.
    first = make_record(descripcion=expected)
    second = make_record(descripcion=expected.replace(' ', '  ') if ' ' in expected else f' {expected}')

    _run(migration_path)

    first.refresh_from_db()
    second.refresh_from_db()
    assert first.descripcion == expected
    assert second.descripcion != expected


@pytest.mark.django_db
def test_market_migration_keeps_connectors_in_lowercase():
    market = make_market(descripcion='3 DE FEBRERO')

    _run('mercado.migrations.0004_capitalizar_datos_existentes')

    market.refresh_from_db()
    assert market.descripcion == '3 de Febrero'
