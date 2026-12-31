import importlib
from datetime import datetime, timezone as dt_timezone

import pytest
from django.apps import apps
from django.db import connection
from django.utils import timezone

from core.tests.factories import make_price_list, make_user

argentina_time = importlib.import_module('autenticacion.migrations.0010_fechas_hora_argentina')


def raw_value(table, column, pk):
    '''
    Valor guardado en la base tal cual, sin la conversión de zona horaria de Django.
    '''
    with connection.cursor() as cursor:
        cursor.execute(f'SELECT {column} FROM {table} WHERE id = %s', [pk])
        return cursor.fetchone()[0]


class FakeSchemaEditor:
    connection = connection


@pytest.mark.django_db
def test_datetimes_are_saved_in_argentina_time():
    user = make_user(last_login=datetime(2026, 12, 30, 17, 30, tzinfo=dt_timezone.utc))

    assert raw_value('autenticacion_usuario', 'last_login', user.pk) == datetime(2026, 12, 30, 14, 30)


@pytest.mark.django_db
def test_datetimes_saved_in_argentina_time_are_read_as_the_same_instant():
    user = make_user()
    with connection.cursor() as cursor:
        cursor.execute(
            'UPDATE autenticacion_usuario SET last_login = %s WHERE id = %s', ['2026-12-30 14:30:00', user.pk],
        )

    user.refresh_from_db()

    assert user.last_login == datetime(2026, 12, 30, 17, 30, tzinfo=dt_timezone.utc)
    assert timezone.localtime(user.last_login).hour == 14


@pytest.mark.django_db
def test_auto_now_fields_are_saved_in_argentina_time():
    price_list = make_price_list()

    saved = raw_value('lista_precios', 'fecha_creacion', price_list.pk)

    assert saved == timezone.localtime(price_list.fecha_creacion).replace(tzinfo=None)


@pytest.mark.django_db
def test_migration_converts_existing_utc_datetimes_to_argentina_time():
    user = make_user()
    with connection.cursor() as cursor:
        cursor.execute(
            'UPDATE autenticacion_usuario SET last_login = %s, approved_at = NULL WHERE id = %s',
            ['2026-12-30 17:30:00', user.pk],
        )

    argentina_time.utc_to_argentina(apps, FakeSchemaEditor())

    assert raw_value('autenticacion_usuario', 'last_login', user.pk) == datetime(2026, 12, 30, 14, 30)
    assert raw_value('autenticacion_usuario', 'approved_at', user.pk) is None


@pytest.mark.django_db
def test_migration_reverse_restores_utc_datetimes():
    user = make_user()
    with connection.cursor() as cursor:
        cursor.execute(
            'UPDATE autenticacion_usuario SET last_login = %s WHERE id = %s', ['2026-12-30 14:30:00', user.pk],
        )

    argentina_time.argentina_to_utc(apps, FakeSchemaEditor())

    assert raw_value('autenticacion_usuario', 'last_login', user.pk) == datetime(2026, 12, 30, 17, 30)


@pytest.mark.django_db
def test_migration_covers_every_datetime_column_of_the_models():
    '''
    Toda columna DATETIME de un modelo instalado tiene que estar en la migración: si no, sus
    registros viejos quedarían corridos 3 horas.
    '''
    model_columns = {
        (model._meta.db_table, field.column)
        for model in apps.get_models()
        for field in model._meta.concrete_fields
        if field.get_internal_type() == 'DateTimeField'
    }
    migrated_columns = {
        (table, column) for table, columns in argentina_time.DATETIME_COLUMNS.items() for column in columns
    }

    assert model_columns == migrated_columns
