import pytest

from core.tests.factories import make_market
from mercado.serializers import MarketCreateSerializer, MarketUpdateSerializer


@pytest.mark.django_db
def test_create_serializer_capitalizes_description():
    serializer = MarketCreateSerializer(data={'descripcion': 'LINIERS'})
    assert serializer.is_valid(), serializer.errors
    assert serializer.validated_data['descripcion'] == 'Liniers'


@pytest.mark.django_db
def test_create_serializer_keeps_connectors_in_lowercase():
    serializer = MarketCreateSerializer(data={'descripcion': '3 DE FEBRERO'})
    assert serializer.is_valid(), serializer.errors
    assert serializer.validated_data['descripcion'] == '3 de Febrero'


@pytest.mark.django_db
def test_update_serializer_capitalizes_description():
    market = make_market(descripcion='Central')
    serializer = MarketUpdateSerializer(market, data={'descripcion': 'mercado  central'})
    assert serializer.is_valid(), serializer.errors
    assert serializer.validated_data['descripcion'] == 'Mercado Central'


@pytest.mark.django_db
def test_partial_update_serializer_capitalizes_description():
    market = make_market(descripcion='Central')
    serializer = MarketUpdateSerializer(market, data={'descripcion': 'gral rodríguez'}, partial=True)
    assert serializer.is_valid(), serializer.errors
    assert serializer.validated_data['descripcion'] == 'Gral. Rodríguez'


@pytest.mark.django_db
def test_create_serializer_duplicate_written_differently():
    make_market(descripcion='Liniers')
    serializer = MarketCreateSerializer(data={'descripcion': 'LINIERS'})
    assert not serializer.is_valid()
    assert serializer.errors['descripcion'] == ['Ya existe un mercado con esa descripción.']
