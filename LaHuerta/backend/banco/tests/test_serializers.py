import pytest

from banco.serializers import BankCreateSerializer, BankUpdateSerializer
from core.tests.factories import make_bank


@pytest.mark.django_db
def test_create_serializer_capitalizes_description():
    serializer = BankCreateSerializer(data={'descripcion': 'banco  NACIÓN'})
    assert serializer.is_valid(), serializer.errors
    assert serializer.validated_data['descripcion'] == 'Banco Nación'


@pytest.mark.django_db
def test_update_serializer_capitalizes_description():
    bank = make_bank(descripcion='Banco Galicia')
    serializer = BankUpdateSerializer(bank, data={'descripcion': 'BANCO PROVINCIA'})
    assert serializer.is_valid(), serializer.errors
    assert serializer.validated_data['descripcion'] == 'Banco Provincia'


@pytest.mark.django_db
def test_create_serializer_duplicate_written_differently():
    make_bank(descripcion='Banco Nación')
    serializer = BankCreateSerializer(data={'descripcion': 'BANCO nación'})
    assert not serializer.is_valid()
    assert serializer.errors['descripcion'] == ['Ya existe un banco con esa descripción.']
