import pytest

from core.tests.factories import make_category
from categoria.serializers import CategorySerializer


@pytest.mark.django_db
def test_create_serializer_capitalizes_description():
    serializer = CategorySerializer(data={'descripcion': 'frutas  SECAS'})
    assert serializer.is_valid(), serializer.errors
    assert serializer.validated_data['descripcion'] == 'Frutas Secas'


@pytest.mark.django_db
def test_update_serializer_capitalizes_description():
    instance = make_category()
    serializer = CategorySerializer(instance, data={'descripcion': 'frutas  secas'})
    assert serializer.is_valid(), serializer.errors
    assert serializer.validated_data['descripcion'] == 'Frutas Secas'


@pytest.mark.django_db
def test_create_serializer_duplicate_written_differently():
    make_category(descripcion='Frutas Secas')
    serializer = CategorySerializer(data={'descripcion': 'FRUTAS  SECAS'})
    assert not serializer.is_valid()
    assert serializer.errors['descripcion'] == ['Ya existe una categoría con esa descripción.']
