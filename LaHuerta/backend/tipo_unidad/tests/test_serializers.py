import pytest

from core.tests.factories import make_unit_type
from tipo_unidad.serializers import UnitTypeSerializer


@pytest.mark.django_db
def test_create_serializer_capitalizes_description():
    serializer = UnitTypeSerializer(data={'descripcion': 'MEDIO  kilo', 'abreviacion': 'mkg', 'tipo_medicion': 'PESO'})
    assert serializer.is_valid(), serializer.errors
    assert serializer.validated_data['descripcion'] == 'Medio Kilo'


@pytest.mark.django_db
def test_update_serializer_capitalizes_description():
    instance = make_unit_type()
    serializer = UnitTypeSerializer(instance, data={'descripcion': 'medio  kilo', 'abreviacion': 'mkg', 'tipo_medicion': 'PESO'})
    assert serializer.is_valid(), serializer.errors
    assert serializer.validated_data['descripcion'] == 'Medio Kilo'


@pytest.mark.django_db
def test_create_serializer_duplicate_written_differently():
    make_unit_type(descripcion='Medio Kilo')
    serializer = UnitTypeSerializer(data={'descripcion': 'MEDIO  KILO', 'abreviacion': 'mkg', 'tipo_medicion': 'PESO'})
    assert not serializer.is_valid()
    assert serializer.errors['descripcion'] == ['Ya existe un tipo de unidad con esa descripción.']


@pytest.mark.django_db
def test_serializer_keeps_abbreviation_as_written():
    serializer = UnitTypeSerializer(data={'descripcion': 'MEDIO  kilo', 'abreviacion': 'mkg', 'tipo_medicion': 'PESO'})
    assert serializer.is_valid(), serializer.errors
    assert serializer.validated_data['abreviacion'] == 'mkg'
