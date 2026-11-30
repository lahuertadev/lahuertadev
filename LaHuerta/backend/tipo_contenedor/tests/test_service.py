import pytest
from unittest.mock import Mock

from tipo_contenedor.service import ContainerTypeService
from tipo_contenedor.exceptions import (
    ContainerEmptyRequirementLockedException,
    ContainerHasEmptyMovementsException,
    ContainerHasProductsException,
)
from core.tests.mocks import mock_container_type


def _build_service(has_products=False, has_empty_movements=False):
    container_type_repository = Mock()
    container_type_repository.modify_container_type.side_effect = lambda container_type, data: container_type
    product_repository = Mock()
    product_repository.verify_products_with_container_type_id.return_value = has_products
    empty_movement_repository = Mock()
    empty_movement_repository.verify_movements_with_container_type_id.return_value = has_empty_movements
    return ContainerTypeService(
        container_type_repository=container_type_repository,
        product_repository=product_repository,
        empty_movement_repository=empty_movement_repository,
    )


# ------------------------- UPDATE --------------------------
def test_update_modifies_the_container_type():
    service = _build_service()
    container_type = mock_container_type(id=1, descripcion="Jaula")
    data = {"descripcion": "Jaulas", "abreviacion": "jau"}

    result = service.update_container_type(container_type, data)

    assert result is container_type
    service.container_type_repository.modify_container_type.assert_called_once_with(container_type, data)


def test_update_stop_requiring_empty_with_movements_raises():
    service = _build_service(has_empty_movements=True)
    container_type = mock_container_type(id=1, requiere_vacio=True)

    with pytest.raises(ContainerEmptyRequirementLockedException):
        service.update_container_type(container_type, {"descripcion": "Jaula", "requiere_vacio": False})

    service.empty_movement_repository.verify_movements_with_container_type_id.assert_called_once_with(1)
    service.container_type_repository.modify_container_type.assert_not_called()


def test_update_stop_requiring_empty_without_movements_is_allowed():
    service = _build_service(has_empty_movements=False)
    container_type = mock_container_type(id=1, requiere_vacio=True)

    service.update_container_type(container_type, {"descripcion": "Jaula", "requiere_vacio": False})

    service.container_type_repository.modify_container_type.assert_called_once()


def test_update_keeping_empty_requirement_does_not_check_movements():
    service = _build_service(has_empty_movements=True)
    container_type = mock_container_type(id=1, requiere_vacio=True)

    service.update_container_type(container_type, {"descripcion": "Jaulas", "requiere_vacio": True})

    service.empty_movement_repository.verify_movements_with_container_type_id.assert_not_called()
    service.container_type_repository.modify_container_type.assert_called_once()


def test_update_without_empty_requirement_keeps_it():
    service = _build_service(has_empty_movements=True)
    container_type = mock_container_type(id=1, requiere_vacio=True)

    service.update_container_type(container_type, {"descripcion": "Jaulas"})

    service.empty_movement_repository.verify_movements_with_container_type_id.assert_not_called()


def test_update_start_requiring_empty_with_movements_is_allowed():
    service = _build_service(has_empty_movements=True)
    container_type = mock_container_type(id=1, requiere_vacio=False)

    service.update_container_type(container_type, {"descripcion": "Bolsa", "requiere_vacio": True})

    service.container_type_repository.modify_container_type.assert_called_once()


# ------------------------- DELETE --------------------------
def test_delete_without_products_or_movements_destroys():
    service = _build_service()
    container_type = mock_container_type(id=1)

    service.delete_container_type(container_type)

    service.container_type_repository.destroy_container_type.assert_called_once_with(container_type)


def test_delete_with_products_raises():
    service = _build_service(has_products=True)
    container_type = mock_container_type(id=1)

    with pytest.raises(ContainerHasProductsException):
        service.delete_container_type(container_type)

    service.product_repository.verify_products_with_container_type_id.assert_called_once_with(1)
    service.container_type_repository.destroy_container_type.assert_not_called()


def test_delete_with_empty_movements_raises():
    service = _build_service(has_empty_movements=True)
    container_type = mock_container_type(id=1)

    with pytest.raises(ContainerHasEmptyMovementsException):
        service.delete_container_type(container_type)

    service.empty_movement_repository.verify_movements_with_container_type_id.assert_called_once_with(1)
    service.container_type_repository.destroy_container_type.assert_not_called()
