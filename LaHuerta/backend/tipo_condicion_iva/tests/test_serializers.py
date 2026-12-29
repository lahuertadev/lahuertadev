import pytest

from core.tests.factories import make_vat_condition
from tipo_condicion_iva.serializers import ConditionIvaTypeSerializer


@pytest.mark.django_db
def test_create_serializer_capitalizes_description():
    serializer = ConditionIvaTypeSerializer(data={'descripcion': 'sujeto  EXENTO'})
    assert serializer.is_valid(), serializer.errors
    assert serializer.validated_data['descripcion'] == 'Sujeto Exento'


@pytest.mark.django_db
def test_update_serializer_capitalizes_description():
    instance = make_vat_condition()
    serializer = ConditionIvaTypeSerializer(instance, data={'descripcion': 'sujeto  exento'})
    assert serializer.is_valid(), serializer.errors
    assert serializer.validated_data['descripcion'] == 'Sujeto Exento'


@pytest.mark.django_db
def test_create_serializer_duplicate_written_differently():
    make_vat_condition(descripcion='Sujeto Exento')
    serializer = ConditionIvaTypeSerializer(data={'descripcion': 'SUJETO  EXENTO'})
    assert not serializer.is_valid()
    assert serializer.errors['descripcion'] == ['Ya existe una condición de IVA con esa descripción.']
