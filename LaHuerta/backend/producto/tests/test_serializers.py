import pytest

from core.tests.factories import make_category, make_container_type, make_product, make_unit_type
from producto.serializers import ProductCreateSerializer, ProductUpdateSerializer


def _product_data(description):
    return {
        'descripcion': description,
        'categoria': make_category().id,
        'tipo_contenedor': make_container_type().id,
        'tipo_unidad': make_unit_type().id,
    }


@pytest.mark.django_db
def test_create_serializer_capitalizes_description():
    serializer = ProductCreateSerializer(data=_product_data('tomate  PERITA'))
    assert serializer.is_valid(), serializer.errors
    assert serializer.validated_data['descripcion'] == 'Tomate Perita'


@pytest.mark.django_db
def test_update_serializer_capitalizes_description():
    product = make_product(descripcion='Tomate Perita')
    serializer = ProductUpdateSerializer(product, data=_product_data('TOMATE CHERRY'))
    assert serializer.is_valid(), serializer.errors
    assert serializer.validated_data['descripcion'] == 'Tomate Cherry'


@pytest.mark.django_db
def test_partial_update_serializer_capitalizes_description():
    product = make_product(descripcion='Tomate Perita')
    serializer = ProductUpdateSerializer(product, data={'descripcion': 'zapallo anco'}, partial=True)
    assert serializer.is_valid(), serializer.errors
    assert serializer.validated_data['descripcion'] == 'Zapallo Anco'


@pytest.mark.django_db
def test_partial_update_serializer_without_description_does_not_add_it():
    product = make_product(descripcion='Tomate Perita')
    serializer = ProductUpdateSerializer(product, data={'cantidad_por_bulto': 10}, partial=True)
    assert serializer.is_valid(), serializer.errors
    assert 'descripcion' not in serializer.validated_data


@pytest.mark.django_db
def test_create_serializer_duplicate_written_differently():
    make_product(descripcion='Tomate Perita')
    serializer = ProductCreateSerializer(data=_product_data('TOMATE perita'))
    assert not serializer.is_valid()
    assert 'descripcion' in serializer.errors
