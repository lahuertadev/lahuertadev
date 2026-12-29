import pytest

from core.tests.factories import make_container_type
from tipo_contenedor.serializers import ContainerTypeSerializer


@pytest.mark.django_db
def test_create_serializer_capitalizes_description():
    serializer = ContainerTypeSerializer(data={'descripcion': 'CAJA  chica', 'abreviacion': 'cch'})
    assert serializer.is_valid(), serializer.errors
    assert serializer.validated_data['descripcion'] == 'Caja Chica'


@pytest.mark.django_db
def test_update_serializer_capitalizes_description():
    instance = make_container_type()
    serializer = ContainerTypeSerializer(instance, data={'descripcion': 'caja  chica', 'abreviacion': 'cch'})
    assert serializer.is_valid(), serializer.errors
    assert serializer.validated_data['descripcion'] == 'Caja Chica'


@pytest.mark.django_db
def test_create_serializer_duplicate_written_differently():
    make_container_type(descripcion='Caja Chica')
    serializer = ContainerTypeSerializer(data={'descripcion': 'CAJA  CHICA', 'abreviacion': 'cch'})
    assert not serializer.is_valid()
    assert serializer.errors['descripcion'] == ['Ya existe un tipo de contenedor con esa descripción.']


@pytest.mark.django_db
def test_serializer_keeps_abbreviation_as_written():
    serializer = ContainerTypeSerializer(data={'descripcion': 'CAJA  chica', 'abreviacion': 'cch'})
    assert serializer.is_valid(), serializer.errors
    assert serializer.validated_data['abreviacion'] == 'cch'
