import importlib

import pytest
from django.apps import apps

from auditoria.constants import BASELINE_CHANGE_REASON
from core.tests.factories import make_expense
from gasto.models import Gasto

baseline_migration = importlib.import_module('auditoria.migrations.0001_estado_inicial')


@pytest.mark.django_db
def test_baseline_saves_a_version_of_the_records_without_history():
    without_history = make_expense()
    Gasto.history.filter(id=without_history.id).delete()
    with_history = make_expense()

    baseline_migration.create_baseline(apps, None)

    baseline = Gasto.history.get(id=without_history.id)
    assert (baseline.history_type, baseline.history_user, baseline.importe) == ('+', None, without_history.importe)
    assert baseline.history_change_reason == BASELINE_CHANGE_REASON
    assert Gasto.history.filter(id=with_history.id).count() == 1


@pytest.mark.django_db
def test_baseline_reason_is_the_one_the_service_recognizes():
    assert baseline_migration.BASELINE_REASON == BASELINE_CHANGE_REASON


@pytest.mark.django_db
def test_reverting_deletes_only_the_baselines():
    expense = make_expense()
    Gasto.history.filter(id=expense.id).delete()
    baseline_migration.create_baseline(apps, None)
    other = make_expense()

    baseline_migration.delete_baseline(apps, None)

    assert not Gasto.history.filter(id=expense.id).exists()
    assert Gasto.history.filter(id=other.id).count() == 1
