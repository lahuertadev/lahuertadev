import pytest

from core.tests.factories import make_expense_type
from tipo_gasto.serializers import ExpenseTypeSerializer


@pytest.mark.django_db
def test_create_serializer_capitalizes_description():
    serializer = ExpenseTypeSerializer(data={'descripcion': 'fletes  Y ACARREOS'})
    assert serializer.is_valid(), serializer.errors
    assert serializer.validated_data['descripcion'] == 'Fletes Y Acarreos'


@pytest.mark.django_db
def test_update_serializer_capitalizes_description():
    instance = make_expense_type()
    serializer = ExpenseTypeSerializer(instance, data={'descripcion': 'fletes  y acarreos'})
    assert serializer.is_valid(), serializer.errors
    assert serializer.validated_data['descripcion'] == 'Fletes Y Acarreos'


@pytest.mark.django_db
def test_create_serializer_duplicate_written_differently():
    make_expense_type(descripcion='Fletes Y Acarreos')
    serializer = ExpenseTypeSerializer(data={'descripcion': 'FLETES  Y ACARREOS'})
    assert not serializer.is_valid()
    assert serializer.errors['descripcion'] == ['Ya existe un tipo de gasto con esa descripción.']
